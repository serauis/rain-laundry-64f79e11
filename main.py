#!/usr/bin/env python3
"""Write the entry image to /output/entry.png (fallback ./output).

The image shows the exact second rain starts on fresh laundry: a single
villain cloud rains only over the clothesline while the sun still laughs
on the other half of the yard, and the owner points accusingly at it.
Standard library only.
"""

import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")
MAX_BYTES = 1_048_576  # 1 MiB gate
MAX_SIDE = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


def validate(data):
    """Check the gate rules: whole PNG/JPEG, <=1 MiB, <=1024x1024."""
    if not data:
        raise ValueError("image is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(f"image is {len(data)} bytes, over the 1 MiB gate")
    if data.startswith(PNG_MAGIC):
        if data[12:16] != b"IHDR":
            raise ValueError("PNG missing IHDR chunk")
        width, height = struct.unpack(">II", data[16:24])
        if not data.rstrip().endswith(b"IEND\xaeB`\x82"):
            raise ValueError("PNG missing IEND chunk (truncated?)")
    elif data.startswith(JPEG_MAGIC):
        width = height = None
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):  # start of frame
                height, width = struct.unpack(">HH", data[i + 5:i + 9])
                break
            seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
            i += 2 + seg_len
        if width is None:
            raise ValueError("JPEG missing start-of-frame segment")
        if not data.rstrip().endswith(b"\xff\xd9"):
            raise ValueError("JPEG missing end-of-image marker (truncated?)")
    else:
        raise ValueError("image is neither PNG nor JPEG (bad magic bytes)")
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"image is {width}x{height}, over the 1024x1024 gate")
    return width, height


def output_path():
    if os.path.isdir("/output") or os.access("/", os.W_OK):
        try:
            os.makedirs("/output", exist_ok=True)
            return "/output/entry.png"
        except OSError:
            pass
    fallback = os.path.join(os.getcwd(), "output")
    os.makedirs(fallback, exist_ok=True)
    return os.path.join(fallback, "entry.png")


def main():
    if not os.path.isfile(SOURCE):
        print(f"missing source image: {SOURCE}", file=sys.stderr)
        return 1
    with open(SOURCE, "rb") as fh:
        data = fh.read()
    try:
        width, height = validate(data)
    except ValueError as exc:
        print(f"invalid entry image: {exc}", file=sys.stderr)
        return 1
    dest = output_path()
    with open(dest, "wb") as fh:
        fh.write(data)
    # Re-read what landed on disk and validate it again, byte for byte.
    with open(dest, "rb") as fh:
        written = fh.read()
    if written != data:
        print("written image differs from source", file=sys.stderr)
        return 1
    validate(written)
    print(f"wrote {dest} ({len(written)} bytes, {width}x{height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
