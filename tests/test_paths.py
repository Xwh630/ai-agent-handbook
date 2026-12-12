import os
import tempfile
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from agent_handbook.ros.paths import (
    PathSafetyError,
    normalize_relpath,
    resolve_within,
)


class PathSafetyTests(unittest.TestCase):
    def test_normalizes_backslashes(self):
        self.assertEqual(normalize_relpath("tests\\test_outcome.py"), "tests/test_outcome.py")

    def test_rejects_parent_traversal(self):
        for value in ("../secret", "a/../../b", "a/..", ".."):
            with self.assertRaises(PathSafetyError, msg=value) as caught:
                normalize_relpath(value)
            self.assertEqual(caught.exception.code, "parent_traversal")

    def test_rejects_absolute_paths(self):
        for value in ("/etc/passwd", "\\windows\\system32", "C:\\secret.txt", "//server/share"):
            with self.assertRaises(PathSafetyError, msg=value):
                normalize_relpath(value)

    def test_rejects_empty_and_nul(self):
        with self.assertRaises(PathSafetyError):
            normalize_relpath("")
        with self.assertRaises(PathSafetyError):
            normalize_relpath("a\x00b")
        with self.assertRaises(PathSafetyError):
            normalize_relpath("a/./b")
        with self.assertRaises(PathSafetyError):
            normalize_relpath("a//b")

    def test_rejects_non_portable_segments(self):
        for value in ("evidence/file.txt:secret", "evidence/trailing.", "evidence/trailing /file"):
            with self.assertRaises(PathSafetyError, msg=value) as caught:
                normalize_relpath(value)
            self.assertEqual(caught.exception.code, "portable_path")

    def test_resolves_inside_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "evidence" / "ok.json"
            target.parent.mkdir()
            target.write_text("{}", encoding="utf-8")
            self.assertEqual(resolve_within(root, "evidence/ok.json"), target.resolve())

    def test_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            root.mkdir()
            outside = Path(tmp) / "outside.txt"
            outside.write_text("secret", encoding="utf-8")
            link = root / "link.txt"
            try:
                os.symlink(outside, link)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are not available")
            with self.assertRaises(PathSafetyError) as caught:
                resolve_within(root, "link.txt")
            self.assertEqual(caught.exception.code, "escapes_root")

    def test_symlink_inside_root_is_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            root.mkdir()
            target = root / "real.txt"
            target.write_text("ok", encoding="utf-8")
            link = root / "link.txt"
            try:
                os.symlink(target, link)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are not available")
            self.assertEqual(resolve_within(root, "link.txt"), target.resolve())


if __name__ == "__main__":
    unittest.main()
