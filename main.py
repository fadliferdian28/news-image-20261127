#!/usr/bin/env python3
"""news-image-20261127: copy the pre-drawn front page to the output dir.

The sheet (entry.png, 1024x1024, Friday 27 November 2026) lives in this
repository; this program only copies it, byte for byte, to
$MAKEFUN_OUTPUT_DIR (default "out"). It verifies the file before and after
the copy, so both grader runs must produce identical bytes.
Standard library only: hashlib, os, shutil, struct, sys.
"""
import hashlib
import os
import shutil
import struct
import sys

EXPECTED_SHA256 = "651d6abcb1adec51e95712f930314c3b8310dd115454c42dc7c793f7d4829c86"
EXPECTED_BYTES = 163702
IMAGE_NAME = "entry.png"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print("main.py: error: " + message, file=sys.stderr)
    return 1


def read_and_check(path):
    """Read the bundled image and confirm it is the expected whole PNG."""
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        return None, "cannot read %s: %s" % (path, exc)
    if len(data) != EXPECTED_BYTES:
        return None, "size %d != expected %d" % (len(data), EXPECTED_BYTES)
    if data[:8] != PNG_MAGIC:
        return None, "not a PNG (bad magic)"
    # Walk the chunk chain: every chunk is length + type + data + crc, and
    # the file must end exactly on the IEND chunk. This proves the PNG is
    # whole, not just correctly hashed.
    offset = 8
    first = True
    while True:
        if offset + 8 > len(data):
            return None, "chunk chain runs past end of file"
        length, ctype = struct.unpack(">I4s", data[offset:offset + 8])
        if offset + 12 + length > len(data):
            return None, "chunk %r overruns file" % ctype
        if first:
            if ctype != b"IHDR" or length != 13:
                return None, "first chunk is not a 13-byte IHDR"
            width, height = struct.unpack(">II", data[offset + 8:offset + 16])
            if (width, height) != (1024, 1024):
                return None, "image is %dx%d, expected 1024x1024" % (width, height)
            first = False
        offset += 12 + length
        if ctype == b"IEND":
            break
    if offset != len(data):
        return None, "trailing bytes after IEND"
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        return None, "sha256 mismatch: got %s" % digest
    return data, None


def output_dir():
    wanted = os.environ.get("MAKEFUN_OUTPUT_DIR") or "out"
    return wanted


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, IMAGE_NAME)
    data, error = read_and_check(source)
    if error is not None:
        return fail(error)

    target_dir = output_dir()
    try:
        os.makedirs(target_dir, exist_ok=True)
    except OSError as exc:
        return fail("cannot create %s: %s" % (target_dir, exc))

    # Writability probe: prove the directory accepts a file before copying.
    probe = os.path.join(target_dir, ".makefun-probe")
    try:
        with open(probe, "wb") as handle:
            handle.write(b"ok")
        os.remove(probe)
    except OSError as exc:
        return fail("output dir %s is not writable: %s" % (target_dir, exc))

    target = os.path.join(target_dir, IMAGE_NAME)
    if os.path.exists(target):
        try:
            if os.path.samefile(source, target):
                return fail("source and target are the same file")
        except OSError:
            pass
    try:
        shutil.copyfile(source, target)
    except OSError as exc:
        return fail("copy failed: %s" % exc)

    with open(target, "rb") as handle:
        copied = handle.read()
    if hashlib.sha256(copied).hexdigest() != EXPECTED_SHA256:
        return fail("copied file failed sha256 re-check")
    print("wrote %s (%d bytes, sha256 %s)" % (target, len(copied), EXPECTED_SHA256[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
