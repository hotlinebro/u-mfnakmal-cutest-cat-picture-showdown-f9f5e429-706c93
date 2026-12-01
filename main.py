#!/usr/bin/env python3
"""Cutest Cat Picture Showdown — entry program (stdlib only).

Writes one AI-generated cat picture to /output/entry.png.

The picture is the repo-shipped assets/cat.jpg: a small ginger kitten
caught mid-yawn, wedged into a cardboard box — cute at a glance, with a
small story in the frame, warm light and a soft palette. The program
validates the image against the scorer gate (whole JPEG, at most 1 MiB,
at most 1024x1024) before writing, then re-reads the written file from
disk and re-validates it, so the self-check proves the file that will
actually be graded, not just the bytes in memory.
"""

import hashlib
import os
import struct
import sys

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "cat.jpg")
OUT_DIR = "/output"
OUT_PATH = os.path.join(OUT_DIR, "entry.png")

MAX_BYTES = 1_048_576  # 1 MiB
MAX_DIM = 1024


def jpeg_dimensions(data: bytes) -> tuple:
    """Return (width, height) of a JPEG, or raise ValueError."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("not a JPEG (missing SOI marker)")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("not a whole JPEG (missing EOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG marker at offset %d" % pos)
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        size = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if size < 2 or pos + 2 + size > len(data):
            raise ValueError("corrupt JPEG segment at offset %d" % pos)
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + size
    raise ValueError("no SOF frame found in JPEG")


def check_gate(data: bytes, label: str) -> tuple:
    """Validate bytes against the scorer gate; return (width, height)."""
    if len(data) > MAX_BYTES:
        raise ValueError(
            "%s: %d bytes exceeds 1 MiB gate" % (label, len(data))
        )
    width, height = jpeg_dimensions(data)
    if width > MAX_DIM or height > MAX_DIM:
        raise ValueError(
            "%s: %dx%d exceeds 1024x1024 gate" % (label, width, height)
        )
    return width, height


def main() -> int:
    if not os.path.isfile(SRC):
        print("error: source image missing: %s" % SRC, file=sys.stderr)
        print("hint: assets/cat.jpg must be committed in the repository",
              file=sys.stderr)
        return 1
    with open(SRC, "rb") as f:
        data = f.read()
    width, height = check_gate(data, "source")

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_PATH, "wb") as f:
        f.write(data)

    # Self-check: read the written file back from disk and re-validate.
    with open(OUT_PATH, "rb") as f:
        written = f.read()
    if written != data:
        raise ValueError("self-check failed: written bytes differ from source")
    w2, h2 = check_gate(written, "written output")
    if (w2, h2) != (width, height):
        raise ValueError("self-check failed: dimensions changed after write")

    digest = hashlib.sha256(written).hexdigest()
    print("entry written: %s" % OUT_PATH)
    print("format: JPEG  size: %d bytes  dimensions: %dx%d" % (len(written), w2, h2))
    print("sha256: %s" % digest)
    print("gate: PASS (<=1 MiB, <=1024x1024)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
