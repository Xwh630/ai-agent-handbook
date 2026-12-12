"""Contract tests for safe doctor scanning on untrusted repositories.

Skipped until the v2 assess implementation is present. The tests intentionally
call only the public scan_project API; they do not require private helpers.
"""
import os
import tempfile
import unittest
from pathlib import Path

from agent_handbook import cli, doctor

ROOT = Path(__file__).resolve().parents[1]
HAS_ASSESS = "assess" in cli.build_parser()._subparsers._group_actions[0].choices


@unittest.skipUnless(HAS_ASSESS, "v2 assess CLI is not implemented on this branch")
class DoctorSecurityContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def reason_codes(self, report):
        return {finding.get("reason_code") for finding in report.get("findings", [])}

    def test_comments_strings_and_dead_constants_are_not_evidence(self):
        self.write(
            "main.py",
            '"""retry checkpoint permission compact fallback save_state"""\n'
            "# max_steps retry fallback permission checkpoint\n"
            'DEAD = "max_steps checkpoint permission retry compact fallback"\n',
        )
        report = doctor.scan_project(self.root)
        self.assertEqual(report["total"], 0)
        self.assertTrue(all(not row["evidence"] for row in report["results"]))

    def test_file_symlink_outside_root_is_not_read(self):
        with tempfile.TemporaryDirectory() as outside:
            secret = Path(outside) / "secret.py"
            secret.write_text("checkpoint retry permission compact fallback save_state\n", encoding="utf-8")
            link = self.root / "linked.py"
            try:
                link.symlink_to(secret)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are not available")
            report = doctor.scan_project(self.root)
            self.assertEqual(report["total"], 0)
            self.assertIn("SYMLINK", self.reason_codes(report))

    def test_directory_symlink_is_not_followed(self):
        with tempfile.TemporaryDirectory() as outside:
            source = Path(outside) / "source.py"
            source.write_text("checkpoint retry permission compact fallback save_state\n", encoding="utf-8")
            link = self.root / "linked-dir"
            try:
                link.symlink_to(Path(outside), target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks are not available")
            report = doctor.scan_project(self.root)
            self.assertEqual(report["total"], 0)
            self.assertIn("SYMLINK", self.reason_codes(report))

    def test_oversized_file_is_bounded_and_reported(self):
        self.write("huge.py", "#" + "x" * (1024 * 1024 + 1))
        report = doctor.scan_project(self.root)
        self.assertIn("OVERSIZED", self.reason_codes(report))

    def test_malformed_encoding_does_not_crash(self):
        (self.root / "broken.py").write_bytes(b"\xff\xfe\x00checkpoint")
        report = doctor.scan_project(self.root)
        self.assertIn("files", report)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO is not available on this platform")
    def test_special_file_does_not_block(self):
        os.mkfifo(self.root / "pipe.py")
        report = doctor.scan_project(self.root)
        self.assertIn("SPECIAL_FILE", self.reason_codes(report))

    def test_repeated_scans_are_deterministic(self):
        self.write("main.py", "checkpoint = True\nretry = 3\n")
        first = doctor.render(doctor.scan_project(self.root))
        second = doctor.render(doctor.scan_project(self.root))
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
