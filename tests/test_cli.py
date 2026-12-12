import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from agent_handbook.cli import main

import _util


def run_cli(argv):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class AssessCommandTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_empty_project_reports_e0_and_exits_zero_without_gate(self):
        code, out, _ = run_cli(["assess", str(self.root), "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["level"], "E0")
        self.assertEqual(payload["score"], 0)
        self.assertIsNone(payload["contract"])

    def test_json_output_is_byte_deterministic(self):
        _util.make_project(self.root, _util.contract_payload({"outcome": _util.dimension("ok")}))
        first = run_cli(["assess", str(self.root), "--json"])[1]
        second = run_cli(["assess", str(self.root), "--json"])[1]
        self.assertEqual(first, second)
        self.assertNotIn(str(self.root), first)

    def test_min_level_gate_sets_exit_code(self):
        _util.make_project(self.root, _util.contract_payload(_util.all_dimensions(claim="ok")))
        self.assertEqual(run_cli(["assess", str(self.root), "--min-level", "E2"])[0], 1)
        self.assertEqual(run_cli(["assess", str(self.root), "--min-level", "E1"])[0], 0)

    def test_min_score_gate_sets_exit_code(self):
        _util.make_project(self.root, _util.contract_payload({"outcome": _util.dimension("ok")}))
        self.assertEqual(run_cli(["assess", str(self.root), "--min-score", "99"])[0], 1)

    def test_malformed_contract_exits_two_with_json_error(self):
        _util.write_text(self.root / "handbook.contract.json", "{not json")
        code, out, _ = run_cli(["assess", str(self.root), "--json"])
        self.assertEqual(code, 2)
        payload = json.loads(out)
        self.assertEqual(payload["error"]["code"], "invalid_json")

    def test_unsafe_contract_path_exits_two(self):
        payload = _util.contract_payload(
            {"outcome": _util.dimension("x", [_util.evidence("file", "../escape.txt")])}
        )
        _util.make_project(self.root, payload)
        code, out, _ = run_cli(["assess", str(self.root), "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["error"]["code"], "unsafe_path")

    def test_json_and_markdown_are_mutually_exclusive(self):
        with self.assertRaises(SystemExit) as caught:
            run_cli(["assess", str(self.root), "--json", "--md"])
        self.assertEqual(caught.exception.code, 2)

    def test_invalid_level_is_a_usage_error(self):
        with self.assertRaises(SystemExit) as caught:
            run_cli(["assess", str(self.root), "--min-level", "E9"])
        self.assertEqual(caught.exception.code, 2)

    def test_output_file_is_written(self):
        _util.make_project(self.root, _util.contract_payload({"outcome": _util.dimension("ok")}))
        target = self.root / "report.json"
        code, out, _ = run_cli(["assess", str(self.root), "--json", "-o", str(target)])
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        payload = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(payload["schema_version"], 1)

    def test_missing_output_directory_is_an_error(self):
        _util.make_project(self.root, _util.contract_payload({"outcome": _util.dimension("ok")}))
        target = self.root / "does-not-exist" / "report.json"
        code, _, stderr = run_cli(["assess", str(self.root), "--json", "-o", str(target)])
        self.assertEqual(code, 2)
        self.assertIn("输出目录不存在", stderr)

    def test_command_evidence_is_never_executed(self):
        marker = self.root / "pwned.txt"
        payload = _util.contract_payload(
            {"outcome": _util.dimension("x", [_util.evidence("command")])},
            options={"allow_commands": True},
        )
        _util.make_project(self.root, payload)
        code, out, _ = run_cli(["assess", str(self.root), "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertFalse(marker.exists())
        self.assertTrue(payload["warnings"])
        reasons = payload["dimensions"][0]["reasons"]
        self.assertIn("evidence_unsupported", [reason["code"] for reason in reasons])


class ReportCommandTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_markdown_report_contains_all_dimensions(self):
        _util.make_project(self.root, _util.contract_payload({"outcome": _util.dimension("ok")}))
        code, out, _ = run_cli(["report", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("# Agent ROS 评估报告", out)
        for name in ("结果契约", "上下文供给", "持久状态", "失败恢复", "权限与安全", "可观测与回放", "评测与对抗", "单位经济"):
            self.assertIn(name, out)
        self.assertIn("未复现", out)

    def test_json_report_is_parseable(self):
        _util.make_project(self.root, _util.contract_payload(_util.all_dimensions(claim="ok")))
        code, out, _ = run_cli(["report", str(self.root), "--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["level"], "E1")

    def test_report_writes_file(self):
        _util.make_project(self.root, _util.contract_payload({"outcome": _util.dimension("ok")}))
        target = self.root / "report.md"
        code, _, stderr = run_cli(["report", str(self.root), "-o", str(target)])
        self.assertEqual(code, 0)
        self.assertIn("报告已写入", stderr)
        self.assertTrue(target.read_text(encoding="utf-8").startswith("# Agent ROS"))


class DoctorCompatibilityTests(unittest.TestCase):
    def test_doctor_still_runs_on_an_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run_cli(["doctor", tmp, "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(out)
            self.assertEqual(payload["total"], 0)
            self.assertEqual(payload["max"], 10)
            self.assertIn("grade", payload)

    def test_doctor_json_shape_is_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text(
                "max_steps = 3\ncompact = True\ncheckpoint = True\nretry = True\npermission = True\n",
                encoding="utf-8",
            )
            code, out, _ = run_cli(["doctor", str(root), "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(out)
            self.assertGreater(payload["total"], 0)
            self.assertEqual(len(payload["pillars"]), 5)
            self.assertIn("weakest", payload)


if __name__ == "__main__":
    unittest.main()
