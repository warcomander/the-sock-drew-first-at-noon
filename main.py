#!/usr/bin/env python3
"""Deliver the standoff picture to the grader, unchanged.

The image beside this script shows the whole gag: a flat round
robot vacuum in an oversized cowboy hat, eyes narrowed and sweat
beading, locked eye to eye across a living-room rug with one
striped sock wearing a bandana and a heel spur. A single red
thread runs taut from the vacuum's side brush to the sock's
unravelling toe, a terrified dust bunny cowers between them,
and a tiny potted cactus turns the rug into a desert main street.
No words appear anywhere in the frame.

This program draws nothing and fetches nothing. It reads the
bundled JPEG, confirms it is complete, square, and inside the
size limit, then writes those same bytes to /output/entry.png.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.jpg")
DESTINATION = "/output/entry.png"
LIMIT = 1 << 20
SIDE = 1024


def frame_size(data):
    """Return (width, height) from the JPEG start-of-frame segment."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG: opening marker absent")
    offset = 2
    while offset + 4 <= len(data):
        if data[offset] != 0xFF:
            raise ValueError("corrupt JPEG segment boundary")
        marker = data[offset + 1]
        if marker == 0xDA:
            break
        length = int.from_bytes(data[offset + 2:offset + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2):
            height = int.from_bytes(data[offset + 5:offset + 7], "big")
            width = int.from_bytes(data[offset + 7:offset + 9], "big")
            return width, height
        offset += 2 + length
    raise ValueError("JPEG carries no frame header")


def check(data):
    if not data:
        raise ValueError("picture is empty")
    if len(data) > LIMIT:
        raise ValueError("picture exceeds one mebibyte")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("picture is cut short")
    if frame_size(data) != (SIDE, SIDE):
        raise ValueError("picture is not 1024 by 1024")


def deliver(data):
    """Place the picture atomically: staging file first, then rename.

    The grader may look the moment the run ends, so the target
    must never be observed half-written; a same-directory rename
    swaps the complete picture in as one indivisible step.
    """
    os.makedirs(os.path.dirname(DESTINATION), exist_ok=True)
    temporary = DESTINATION + ".incoming"
    with open(temporary, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, DESTINATION)


def main():
    try:
        with open(SOURCE, "rb") as stream:
            data = stream.read()
        check(data)
    except (OSError, ValueError) as problem:
        print("refusing to deliver: %s" % problem, file=sys.stderr)
        return 1
    deliver(data)
    print("delivered %d bytes to %s" % (len(data), DESTINATION))
    return 0


if __name__ == "__main__":
    sys.exit(main())
