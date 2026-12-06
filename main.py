#!/usr/bin/env python3
"""Entry for make.fun "Sum up 6 December's world news in one image".

image.png next to this file is a 1024x1024 broadsheet front page for
Sunday 6 December 2026: a dated masthead over a red subline, region
chips, a six-entry UTC timeline, thirteen numbered story cards, a
"The Day in Numbers" box, sixteen ALSO lines, a dotted world map with
pins, and a DATE CHECK footer. Twenty-nine stories, five regions.

The day in one breath: a drone explodes beside a Christmas tree in
Zaporizhzhia; Iran claims five tankers ablaze in Hormuz; eight
hostages die at Pakistan's Reko Diq mine; Gambia counts marbles with
Barrow favoured; Gaza camps flood again; and a Fujian tunnel fire
kills 26. Sources are named on every card, and one-sided claims are
labelled CLAIM on the page.

This program only validates the bundled page against the gate limits
(PNG signature, dimensions, size, chunk CRCs) and copies it unchanged
to entry.png in the output directory. Deterministic: no network, no
clock, no randomness.
"""

import os
import struct
import sys
import zlib
from pathlib import Path

SIZE_CAP = 1_048_576
SIDE_CAP = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
CARD_COUNT = 13
ALSO_COUNT = 16
REGION_COUNT = 5


def fail(message):
    sys.stderr.write("entry check failed: %s\n" % message)
    raise SystemExit(1)


def read_page():
    here = Path(__file__).resolve().parent
    page = here / "image.png"
    if not page.exists():
        fail("image.png not found beside main.py")
    data = page.read_bytes()
    if len(data) > SIZE_CAP:
        fail("image.png is %d bytes; cap is %d" % (len(data), SIZE_CAP))
    if data[:8] != PNG_MAGIC:
        fail("image.png lacks the PNG signature")
    width, height = struct.unpack(">II", data[16:24])
    if width > SIDE_CAP or height > SIDE_CAP:
        fail("page is %dx%d; cap is %dx%d" % (width, height, SIDE_CAP, SIDE_CAP))
    walk_chunks(data)
    return data


def walk_chunks(data):
    """Verify the PNG chunk chain end to end, CRC by CRC."""
    pos = 8
    seen = []
    while pos < len(data):
        if pos + 8 > len(data):
            fail("truncated chunk header at byte %d" % pos)
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body_start = pos + 8
        body_end = body_start + length
        if body_end + 4 > len(data):
            fail("chunk %r overruns the file" % kind)
        stored_crc, = struct.unpack(">I", data[body_end:body_end + 4])
        actual_crc = zlib.crc32(data[body_start:body_end],
                                zlib.crc32(kind)) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            fail("chunk %r fails its CRC32" % kind)
        seen.append(kind)
        pos = body_end + 4
        if kind == b"IEND":
            break
    if not seen or seen[0] != b"IHDR":
        fail("first chunk is not IHDR")
    if seen.count(b"IHDR") != 1:
        fail("expected exactly one IHDR chunk")
    if not seen or seen[-1] != b"IEND":
        fail("no IEND trailer; the page is cut short")
    if pos != len(data):
        fail("trailing bytes after IEND")


def main():
    data = read_page()
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    target.write_bytes(data)
    if target.read_bytes() != data:
        fail("written entry.png differs from image.png")
    print("entry.png written: %d bytes, %d cards + %d also lines, %d regions"
          % (len(data), CARD_COUNT, ALSO_COUNT, REGION_COUNT))


if __name__ == "__main__":
    main()
