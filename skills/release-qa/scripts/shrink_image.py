#!/usr/bin/env python3
"""Makes a copy of a screenshot 800 px on its long side, for release-qa, so a
session that must look at a screenshot itself reads the small copy, never the
full-size image.

Usage:
  shrink_image.py IMAGE [COPY]

COPY defaults to IMAGE's name with "-800" before the extension, in the same
folder. A COPY always gets IMAGE's extension, so the copy keeps the image's
format (`small.jpg` for a PNG becomes `small.png`); the path printed is the one
written. The original is never changed. It uses the first of these that's
installed: `sips` (macOS), ImageMagick (`magick`, or the older `convert`), or
Python's Pillow. It doesn't make an image larger, except with `sips`.

It prints the copy's path and exits 0. A tool that's installed but fails is
passed over for the next. It exits 1 when none of the tools is installed
(saying so) or every one installed failed (with each one's error), and 2 for
bad arguments.
"""
import os
import shutil
import subprocess
import sys

LONG_SIDE = 800
USAGE = "Usage: shrink_image.py IMAGE [COPY]"


class ShrinkError(Exception):
    """The image couldn't be shrunk; the message says why."""


def default_copy(image):
    stem, ext = os.path.splitext(image)
    return f"{stem}-{LONG_SIDE}{ext or '.png'}"


def with_image_extension(copy, image):
    """The copy's path with the image's extension, so every tool writes the
    image's own format: sips doesn't convert without `-s format`, and Pillow
    can't write a PNG's transparency as JPEG."""
    ext = os.path.splitext(image)[1]
    stem, copy_ext = os.path.splitext(copy)
    return copy if copy_ext == ext else stem + ext


def same_file(a, b):
    """True when a and b are one file: through links, and ignoring case on
    macOS, whose usual filesystem doesn't tell names apart by case."""
    ra, rb = os.path.realpath(a), os.path.realpath(b)
    if sys.platform == "darwin":
        ra, rb = ra.casefold(), rb.casefold()
    if ra == rb:
        return True
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def commands(image, copy):
    """The command-line tools to try, in order: (name, argv)."""
    size = f"{LONG_SIDE}x{LONG_SIDE}>"
    return [
        ("sips", ["sips", "-Z", str(LONG_SIDE), image, "--out", copy]),
        ("magick", ["magick", image, "-resize", size, copy]),
        ("convert", ["convert", image, "-resize", size, copy]),
    ]


def run(name, argv):
    try:
        out = subprocess.run(argv, capture_output=True, text=True)
    except OSError as e:
        raise ShrinkError(f"can't run {name}: {e}")
    if out.returncode != 0:
        message = (out.stderr or out.stdout).strip()
        raise ShrinkError(f"{name} failed (exit {out.returncode}): {message}")


def with_pillow(image, copy):
    """Shrinks with Pillow; returns False when Pillow isn't installed."""
    try:
        from PIL import Image
    except ImportError:
        return False
    try:
        with Image.open(image) as img:
            img.thumbnail((LONG_SIDE, LONG_SIDE))
            img.save(copy)
    except Exception as e:  # Pillow raises several kinds for a bad image.
        raise ShrinkError(f"Pillow failed: {e}")
    return True


def shrink(image, copy):
    """Writes the copy with the first tool that works; returns the tool's name.

    A tool that's installed but fails (or writes no copy) is passed over for the
    next one, then Pillow. Only when every one fails does it raise, with each
    one's error.
    """
    errors = []
    for name, argv in commands(image, copy):
        if not shutil.which(name):
            continue
        try:
            run(name, argv)
            if not os.path.isfile(copy):
                raise ShrinkError(f"{name} failed: it reported success but wrote no copy")
            return name
        except ShrinkError as e:
            errors.append(str(e))
    try:
        if with_pillow(image, copy):
            return "Pillow"
    except ShrinkError as e:
        errors.append(str(e))
    if errors:
        raise ShrinkError("every tool installed failed:\n  " + "\n  ".join(errors))
    raise ShrinkError(
        "none of sips, ImageMagick (magick or convert) or Pillow is installed, "
        "so the screenshot can't be shrunk. Install one (for example "
        "`pip install pillow`), or have a subagent look at the image instead."
    )


def main(argv):
    if len(argv) not in (1, 2):
        print(USAGE, file=sys.stderr)
        return 2
    image = argv[0]
    copy = with_image_extension(argv[1], image) if len(argv) == 2 else default_copy(image)
    if not os.path.isfile(image):
        print(f"No such image: {image}", file=sys.stderr)
        return 2
    if same_file(copy, image):
        print("The copy can't be the same file as the image: the original is never changed.", file=sys.stderr)
        return 2
    try:
        shrink(image, copy)
    except ShrinkError as e:
        print(f"shrink_image.py: {e}", file=sys.stderr)
        return 1
    print(copy)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
