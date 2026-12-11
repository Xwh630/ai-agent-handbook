import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from agent_handbook.ros import load_assessment
from agent_handbook.ros.assess import evaluate_gate

EVIDENCE_FILES = (
    "authority.json",
    "checkpoint.json",
    "context.json",
    "cost.json",
    "eval-results.json",
    "outcome.json",
    "recovery.json",
    "replay.json",
    "report.md",
    "trace.json",
)


def _load_agent_module(project: Path):
    name = "reference_agent_{}".format(abs(hash(str(project))) % 1000000)
    spec = importlib.util.spec_from_file_location(name, project / "agent.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class ReferenceProjectTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name) / "12-agent-ros-reference"
        shutil.copytree(
            _bootstrap.REFERENCE_PROJECT,
            self.project,
            ignore=shutil.ignore_patterns("__pycache__", "output", "*.pyc"),
        )
        self.module = _load_agent_module(self.project)
        self.committed = {
            name: (self.project / "evidence" / name).read_bytes() for name in EVIDENCE_FILES
        }

    def tearDown(self):
        self._tmp.cleanup()

    def _regenerate(self):
        cwd = os.getcwd()
        os.chdir(str(self.project))
        try:
            self.module.write_evidence(self.project / "evidence")
        finally:
            os.chdir(cwd)

    def test_committed_evidence_matches_code(self):
        self._regenerate()
        for name in EVIDENCE_FILES:
            self.assertEqual(
                (self.project / "evidence" / name).read_bytes(),
                self.committed[name],
                "{} drifted from committed evidence".format(name),
            )

    def test_regeneration_is_deterministic(self):
        self._regenerate()
        first = {name: (self.project / "evidence" / name).read_bytes() for name in EVIDENCE_FILES}
        self._regenerate()
        second = {name: (self.project / "evidence" / name).read_bytes() for name in EVIDENCE_FILES}
        self.assertEqual(first, second)

    def test_reference_project_reaches_e3(self):
        self._regenerate()
        assessment, contract = load_assessment(self.project)
        self.assertIsNotNone(contract)
        self.assertEqual(assessment.level, "E3")
        self.assertEqual(assessment.score, 85)
        for item in assessment.dimensions:
            self.assertEqual(item.level, "E3", item.key)
        gate = evaluate_gate(assessment, min_level="E3", min_score=80)
        self.assertTrue(gate["passed"])

    def test_verify_command_accepts_generated_evidence(self):
        self._regenerate()
        ok, errors = self.module.verify_evidence(self.project / "evidence")
        self.assertTrue(ok, errors)

    def test_tampered_trace_is_rejected(self):
        self._regenerate()
        trace_path = self.project / "evidence" / "trace.json"
        trace_path.write_text('{"events": []}', encoding="utf-8")
        ok, errors = self.module.verify_evidence(self.project / "evidence")
        self.assertFalse(ok)
        self.assertTrue(errors)


class WeakFixtureTests(unittest.TestCase):
    def test_weak_fixture_is_only_e1_and_fails_e2_gate(self):
        assessment, contract = load_assessment(_bootstrap.WEAK_PROJECT)
        self.assertIsNotNone(contract)
        self.assertEqual(assessment.level, "E1")
        gate = evaluate_gate(assessment, min_level="E2")
        self.assertFalse(gate["passed"])

    def test_weak_fixture_has_no_run_artifact(self):
        assessment, _ = load_assessment(_bootstrap.WEAK_PROJECT)
        for item in assessment.dimensions:
            for evidence in item.evidence:
                if evidence.status == "verified":
                    self.assertNotIn(evidence.kind, {"trace", "replay", "checkpoint", "report", "cost", "eval"})


if __name__ == "__main__":
    unittest.main()
