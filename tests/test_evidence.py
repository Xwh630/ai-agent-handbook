import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _bootstrap  # noqa: F401
from agent_handbook.ros.contract import EvidenceSpec
from agent_handbook.ros import evidence as evidence_mod
from agent_handbook.ros.evidence import inspect_evidence


class EvidenceInspectionTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, content, encoding="utf-8"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode(encoding) if isinstance(content, str) else content)
        return path

    def inspect(self, kind, path, **assertions):
        return inspect_evidence(EvidenceSpec(kind=kind, path=path, assertions=assertions), self.root, 0)

    def test_plain_file_is_verified(self):
        self.write("a.txt", "hello")
        result = self.inspect("file", "a.txt")
        self.assertEqual(result.status, "verified")
        self.assertEqual(result.reason, "ok")
        self.assertIn("exists", result.checks)

    def test_missing_file(self):
        result = self.inspect("trace", "missing.json")
        self.assertEqual(result.status, "missing")
        self.assertEqual(result.reason, "file_missing")

    def test_empty_file(self):
        self.write("empty.txt", "")
        result = self.inspect("file", "empty.txt")
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.reason, "empty_file")

    def test_directory_is_not_a_file(self):
        (self.root / "dir").mkdir()
        result = self.inspect("file", "dir")
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.reason, "not_a_file")

    def test_binary_file_is_rejected(self):
        self.write("blob.bin", b"\xff\xfe\x00")
        result = self.inspect("file", "blob.bin")
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.reason, "not_utf8")

    def test_contains_passes_and_fails(self):
        self.write("a.py", "def test_ok():\n    pass\n")
        self.assertEqual(self.inspect("test", "a.py", contains="test_ok").status, "verified")
        failed = self.inspect("test", "a.py", contains="does_not_exist")
        self.assertEqual(failed.status, "failed")
        self.assertEqual(failed.reason, "assertion_failed:contains")

    def test_not_contains(self):
        self.write("a.py", "danger()\n")
        result = self.inspect("file", "a.py", not_contains="danger")
        self.assertEqual(result.reason, "assertion_failed:not_contains")

    def test_json_path_equals(self):
        self.write("r.json", json.dumps({"outcome": {"ok": True}}))
        self.assertEqual(self.inspect("report", "r.json", json_path="outcome.ok", equals=True).status, "verified")
        failed = self.inspect("report", "r.json", json_path="outcome.ok", equals=False)
        self.assertEqual(failed.reason, "assertion_failed:equals")

    def test_json_path_missing(self):
        self.write("r.json", json.dumps({"outcome": {}}))
        result = self.inspect("report", "r.json", json_path="outcome.ok", min_value=1)
        self.assertEqual(result.reason, "json_path_missing")

    def test_invalid_json(self):
        self.write("r.json", "{not json")
        result = self.inspect("report", "r.json", json_path="a")
        self.assertEqual(result.reason, "invalid_json")

    def test_numeric_bounds(self):
        self.write("r.json", json.dumps({"n": 3}))
        self.assertEqual(self.inspect("eval", "r.json", json_path="n", min_value=3).status, "verified")
        self.assertEqual(self.inspect("eval", "r.json", json_path="n", max_value=3).status, "verified")
        self.assertEqual(self.inspect("eval", "r.json", json_path="n", min_value=4).reason, "assertion_failed:min_value")
        self.assertEqual(self.inspect("eval", "r.json", json_path="n", max_value=2).reason, "assertion_failed:max_value")

    def test_bool_is_not_a_number(self):
        self.write("r.json", json.dumps({"n": True}))
        result = self.inspect("eval", "r.json", json_path="n", min_value=0)
        self.assertEqual(result.reason, "assertion_failed:min_value")

    def test_min_bytes(self):
        self.write("a.txt", "abc")
        self.assertEqual(self.inspect("file", "a.txt", min_bytes=3).status, "verified")
        self.assertEqual(self.inspect("file", "a.txt", min_bytes=4).reason, "assertion_failed:min_bytes")

    def test_command_evidence_is_never_executed(self):
        result = self.inspect("command", None)
        self.assertEqual(result.status, "unsupported")
        self.assertEqual(result.reason, "command_execution_disabled")

    def test_traversal_is_rejected(self):
        result = inspect_evidence(EvidenceSpec(kind="file", path="../outside.txt", assertions={}), self.root, 0)
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.reason, "parent_traversal")

    def test_ci_evidence_must_invoke_assess_gate(self):
        self.write("ci.yml", "name: test\n")
        result = self.inspect("ci", "ci.yml")
        self.assertEqual(result.reason, "ci_gate_missing")
        self.write("ci.yml", "run: handbook assess . --min-level E3\n")
        self.assertEqual(self.inspect("ci", "ci.yml").status, "verified")

    def test_size_limit(self):
        self.write("big.txt", "x" * 32)
        with mock.patch.object(evidence_mod, "MAX_EVIDENCE_BYTES", 16):
            result = self.inspect("file", "big.txt")
        self.assertEqual(result.reason, "file_too_large")

    def test_total_budget_stops_before_reading_next_file(self):
        self.write("first.txt", "12345678")
        self.write("second.txt", "abcdefgh")
        specs = (
            EvidenceSpec(kind="file", path="first.txt", assertions={}),
            EvidenceSpec(kind="file", path="second.txt", assertions={}),
        )
        with mock.patch.object(evidence_mod, "MAX_TOTAL_EVIDENCE_BYTES", 10):
            results = evidence_mod.inspect_all(specs, self.root)
        self.assertEqual(results[0].status, "verified")
        self.assertEqual(results[1].reason, "total_size_limit")


if __name__ == "__main__":
    unittest.main()
