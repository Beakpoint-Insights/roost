#!/usr/bin/env python3
"""Tests skills/release-qa/scripts/shrink_image.py with no real images and none
of its tools installed: a fake PATH holds stand-ins for `sips`, `magick` and
`convert` that record how they were called, and a fake `PIL` package stands in
for Pillow.

Run: python3 scripts/shrink-image.test.py
"""
import contextlib
import io
import os
import stat
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "release-qa", "scripts", "shrink_image.py")
sys.path.insert(0, os.path.dirname(SCRIPT))

import shrink_image  # noqa: E402

# A stand-in tool: it records its name and arguments, then writes the copy
# (the last argument for ImageMagick, the one after --out for sips).
FAKE_TOOL = """#!/bin/sh
echo "${0##*/} $*" >> "$CALLS"
out=""
prev=""
for a in "$@"; do
  if [ "$prev" = "--out" ]; then out="$a"; fi
  prev="$a"
done
if [ -z "$out" ]; then for a in "$@"; do out="$a"; done; fi
echo shrunk > "$out"
"""

FAILING_TOOL = """#!/bin/sh
echo "${0##*/} $*" >> "$CALLS"
echo "it broke" >&2
exit 3
"""


class ShrinkImageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.bin = os.path.join(self.dir, "bin")
        os.mkdir(self.bin)
        self.calls = os.path.join(self.dir, "calls.txt")
        self.image = os.path.join(self.dir, "charter-1 key shown.png")
        with open(self.image, "w") as f:
            f.write("not really a png")
        # Only the fake PATH, and no Pillow, unless a test adds them.
        env = {"PATH": self.bin, "CALLS": self.calls}
        self.env = mock.patch.dict(os.environ, env, clear=False)
        self.env.start()
        self.no_pil = mock.patch.dict(sys.modules, {"PIL": None, "PIL.Image": None})
        self.no_pil.start()

    def tearDown(self):
        self.no_pil.stop()
        self.env.stop()
        self.tmp.cleanup()

    def tool(self, name, body=FAKE_TOOL):
        path = os.path.join(self.bin, name)
        with open(path, "w") as f:
            f.write(body)
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)

    def fake_pillow(self, fail=False):
        """Installs a fake PIL whose thumbnail() records the size asked for."""
        seen = {}

        class FakeImage:
            def __init__(self, path):
                seen["opened"] = path

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def thumbnail(self, size):
                seen["size"] = size

            def save(self, path):
                if fail:
                    raise OSError("cannot identify image file")
                seen["saved"] = path
                with open(path, "w") as f:
                    f.write("shrunk")

        image_module = types.ModuleType("PIL.Image")
        image_module.open = FakeImage
        pil = types.ModuleType("PIL")
        pil.Image = image_module
        self.no_pil.stop()
        self.no_pil = mock.patch.dict(sys.modules, {"PIL": pil, "PIL.Image": image_module})
        self.no_pil.start()
        return seen

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = shrink_image.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def called(self):
        if not os.path.exists(self.calls):
            return []
        with open(self.calls) as f:
            return f.read().splitlines()

    # Which tool it picks

    def test_sips_first(self):
        self.tool("sips")
        self.tool("magick")
        self.tool("convert")
        code, out, err = self.run_main(self.image)
        self.assertEqual(code, 0, err)
        copy = os.path.join(self.dir, "charter-1 key shown-800.png")
        self.assertEqual(out.strip(), copy)
        self.assertEqual(self.called(), [f"sips -Z 800 {self.image} --out {copy}"])
        self.assertTrue(os.path.exists(copy))

    def test_magick_without_sips(self):
        self.tool("magick")
        self.tool("convert")
        code, out, err = self.run_main(self.image)
        self.assertEqual(code, 0, err)
        copy = out.strip()
        self.assertEqual(self.called(), [f"magick {self.image} -resize 800x800> {copy}"])

    def test_convert_without_magick(self):
        self.tool("convert")
        code, out, err = self.run_main(self.image)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.called(), [f"convert {self.image} -resize 800x800> {out.strip()}"])

    def test_pillow_without_any_command(self):
        seen = self.fake_pillow()
        code, out, err = self.run_main(self.image)
        self.assertEqual(code, 0, err)
        self.assertEqual(seen["opened"], self.image)
        self.assertEqual(seen["size"], (800, 800))
        self.assertEqual(seen["saved"], out.strip())
        self.assertEqual(self.called(), [])

    def test_a_command_before_pillow(self):
        seen = self.fake_pillow()
        self.tool("convert")
        code, _, err = self.run_main(self.image)
        self.assertEqual(code, 0, err)
        self.assertEqual(len(self.called()), 1)
        self.assertNotIn("opened", seen)

    # None installed

    def test_none_installed(self):
        copy = os.path.join(self.dir, "copy.png")
        code, out, err = self.run_main(self.image, copy)
        self.assertNotEqual(code, 0)
        self.assertEqual(out, "")
        for name in ("sips", "ImageMagick", "Pillow"):
            self.assertIn(name, err)
        self.assertIn("none", err.lower())
        self.assertFalse(os.path.exists(copy))

    def test_none_installed_from_the_command_line(self):
        # The script on its own, as a skill runs it: no tools on PATH, no Pillow.
        env = {"PATH": self.bin, "CALLS": self.calls, "PYTHONPATH": self.dir}
        os.mkdir(os.path.join(self.dir, "PIL"))
        with open(os.path.join(self.dir, "PIL", "__init__.py"), "w") as f:
            f.write("raise ImportError('no Pillow here')\n")
        result = subprocess.run(
            [sys.executable, SCRIPT, self.image],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("none of sips, ImageMagick", result.stderr)

    # Where the copy goes, and failures

    def test_copy_where_asked(self):
        self.tool("sips")
        copy = os.path.join(self.dir, "small.png")
        code, out, err = self.run_main(self.image, copy)
        self.assertEqual(code, 0, err)
        self.assertEqual(out.strip(), copy)
        self.assertTrue(os.path.exists(copy))

    def test_copy_keeps_the_images_format(self):
        # Every tool then writes the same format: sips doesn't convert without
        # -s format, and Pillow can't write a PNG's alpha channel as JPEG.
        self.tool("sips")
        asked = os.path.join(self.dir, "small.jpg")
        code, out, err = self.run_main(self.image, asked)
        self.assertEqual(code, 0, err)
        copy = os.path.join(self.dir, "small.png")
        self.assertEqual(out.strip(), copy)
        self.assertEqual(self.called(), [f"sips -Z 800 {self.image} --out {copy}"])
        self.assertFalse(os.path.exists(asked))

    def test_copy_without_an_extension_gets_the_images(self):
        seen = self.fake_pillow()
        code, out, err = self.run_main(self.image, os.path.join(self.dir, "small"))
        self.assertEqual(code, 0, err)
        self.assertEqual(seen["saved"], os.path.join(self.dir, "small.png"))
        self.assertEqual(out.strip(), seen["saved"])

    def test_a_copy_that_becomes_the_original_is_refused(self):
        self.tool("sips")
        stem = os.path.splitext(self.image)[0]
        code, _, err = self.run_main(self.image, stem + ".jpg")
        self.assertEqual(code, 2)
        self.assertIn("same file", err)
        self.assertEqual(self.called(), [])

    def test_never_overwrites_the_original(self):
        self.tool("sips")
        code, out, err = self.run_main(self.image, self.image)
        self.assertEqual(code, 2)
        self.assertIn("same file", err)
        self.assertEqual(self.called(), [])

    def test_never_overwrites_the_original_through_a_link(self):
        self.tool("sips")
        link = os.path.join(self.dir, "link.png")
        os.symlink(self.image, link)
        code, _, err = self.run_main(self.image, link)
        self.assertEqual(code, 2)
        self.assertIn("same file", err)
        self.assertEqual(self.called(), [])

    def test_never_overwrites_the_original_by_case_on_macos(self):
        self.tool("sips")
        other_case = os.path.join(self.dir, "CHARTER-1 KEY SHOWN.png")
        with mock.patch.object(shrink_image.sys, "platform", "darwin"):
            code, _, err = self.run_main(self.image, other_case)
        self.assertEqual(code, 2)
        self.assertIn("same file", err)
        self.assertEqual(self.called(), [])

    def test_case_matters_elsewhere(self):
        self.tool("sips")
        other_case = os.path.join(self.dir, "CHARTER-1 KEY SHOWN.png")
        with mock.patch.object(shrink_image.sys, "platform", "linux"):
            code, out, err = self.run_main(self.image, other_case)
        self.assertEqual(code, 0, err)
        self.assertEqual(out.strip(), other_case)

    def test_missing_image(self):
        self.tool("sips")
        code, out, err = self.run_main(os.path.join(self.dir, "nope.png"))
        self.assertEqual(code, 2)
        self.assertIn("nope.png", err)
        self.assertEqual(self.called(), [])

    def test_tool_fails(self):
        self.tool("sips", FAILING_TOOL)
        code, out, err = self.run_main(self.image)
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("sips", err)
        self.assertIn("it broke", err)

    def test_a_failing_tool_falls_through_to_the_next(self):
        self.tool("sips", FAILING_TOOL)
        self.tool("convert")
        code, out, err = self.run_main(self.image)
        self.assertEqual(code, 0, err)
        copy = out.strip()
        self.assertEqual(
            [line.split()[0] for line in self.called()], ["sips", "convert"]
        )
        self.assertTrue(os.path.exists(copy))

    def test_failing_tools_fall_through_to_pillow(self):
        seen = self.fake_pillow()
        self.tool("sips", FAILING_TOOL)
        self.tool("magick", FAILING_TOOL)
        code, out, err = self.run_main(self.image)
        self.assertEqual(code, 0, err)
        self.assertEqual(seen["saved"], out.strip())

    def test_every_error_when_all_fail(self):
        self.fake_pillow(fail=True)
        self.tool("sips", FAILING_TOOL)
        self.tool("convert", FAILING_TOOL)
        code, out, err = self.run_main(self.image)
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        for name in ("sips failed", "convert failed", "Pillow failed"):
            self.assertIn(name, err)
        self.assertIn("cannot identify image file", err)

    def test_a_tool_that_writes_nothing_is_a_failure(self):
        self.tool("sips", "#!/bin/sh\necho \"${0##*/} $*\" >> \"$CALLS\"\n")
        self.tool("convert")
        code, out, err = self.run_main(self.image)
        self.assertEqual(code, 0, err)
        self.assertEqual(len(self.called()), 2)

    def test_pillow_fails(self):
        self.fake_pillow(fail=True)
        code, out, err = self.run_main(self.image)
        self.assertEqual(code, 1)
        self.assertIn("Pillow", err)
        self.assertIn("cannot identify image file", err)

    def test_bad_arguments(self):
        code, _, err = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("Usage", err)
        code, _, _ = self.run_main("a.png", "b.png", "c.png")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
