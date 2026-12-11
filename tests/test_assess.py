import json
import tempfile
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from agent_handbook.ros.assess import assess, evaluate_gate, to_dict
from agent_handbook.ros.contract import parse_contract

import _util


def _parse(payload):
    return parse_contract(json.dumps(payload), source=Path("handbook.contract.json"))


class LevelLadderTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, name, content):
        _util.write_text(self.root / name, content)

    def assess(self, dimensions):
        contract = _parse(_util.contract_payload(dimensions))
        return assess(self.root, contract)

    def test_missing_contract_is_e0(self):
        assessment = assess(self.root, None)
        self.assertEqual(assessment.level, "E0")
        self.assertEqual(assessment.score, 0)
        self.assertEqual(assessment.dimensions[0].reasons[0].code, "contract_missing")

    def test_claim_only_is_e1(self):
        assessment = self.assess({"outcome": _util.dimension("we will check it")})
        self.assertEqual(assessment.dimension("outcome").level, "E1")
        self.assertIn("no_evidence", [reason.code for reason in assessment.dimension("outcome").reasons])

    def test_static_file_without_run_artifact_stays_e1(self):
        self._write("agent.py", "def run():\n    pass\n")
        assessment = self.assess(
            {"outcome": _util.dimension("checked", [_util.evidence("file", "agent.py")])}
        )
        self.assertEqual(assessment.dimension("outcome").level, "E1")
        self.assertIn("no_run_artifact", [reason.code for reason in assessment.dimension("outcome").reasons])

    def test_run_artifact_is_e2(self):
        self._write("trace.json", json.dumps({"events": [{"seq": 1}]}))
        assessment = self.assess(
            {"outcome": _util.dimension("checked", [_util.evidence("trace", "trace.json")])}
        )
        self.assertEqual(assessment.dimension("outcome").level, "E2")

    def test_test_and_result_are_e3(self):
        self._write("trace.json", "{}")
        self._write("test_outcome.py", "def test_ok():\n    assert True\n")
        self._write("eval.json", json.dumps({"failed": 0}))
        assessment = self.assess(
            {
                "outcome": _util.dimension(
                    "checked",
                    [
                        _util.evidence("trace", "trace.json"),
                        _util.evidence("test", "test_outcome.py"),
                        _util.evidence("eval", "eval.json", json_path="failed", equals=0),
                    ],
                )
            }
        )
        self.assertEqual(assessment.dimension("outcome").level, "E3")

    def test_ci_and_monitor_are_e4(self):
        self._write("trace.json", "{}")
        self._write("test_outcome.py", "def test_ok():\n    assert True\n")
        self._write("eval.json", json.dumps({"failed": 0}))
        self._write("ci.yml", "run: handbook assess . --min-level E3\n")
        self._write("monitor.json", json.dumps({"threshold": 0.99}))
        assessment = self.assess(
            {
                "outcome": _util.dimension(
                    "checked",
                    [
                        _util.evidence("trace", "trace.json"),
                        _util.evidence("test", "test_outcome.py"),
                        _util.evidence("eval", "eval.json", json_path="failed", equals=0),
                        _util.evidence("ci", "ci.yml"),
                        _util.evidence("monitor", "monitor.json"),
                    ],
                )
            }
        )
        self.assertEqual(assessment.dimension("outcome").level, "E4")

    def test_overall_level_is_the_weakest_dimension(self):
        self._write("trace.json", "{}")
        self._write("eval.json", json.dumps({"failed": 0}))
        self._write("test.py", "def test_ok():\n    assert True\n")
        strong = _util.dimension(
            "checked",
            [
                _util.evidence("trace", "trace.json"),
                _util.evidence("test", "test.py"),
                _util.evidence("eval", "eval.json"),
            ],
        )
        dimensions = _util.all_dimensions(items=[_util.evidence("trace", "trace.json")])
        dimensions["outcome"] = strong
        dimensions["context"] = _util.dimension("context claim")
        assessment = self.assess(dimensions)
        self.assertEqual(assessment.dimension("outcome").level, "E3")
        self.assertEqual(assessment.dimension("context").level, "E1")
        self.assertEqual(assessment.level, "E1")

    def test_weights_sum_to_100_and_e3_scores_85(self):
        self._write("trace.json", "{}")
        self._write("test.py", "def test_ok():\n    assert True\n")
        self._write("eval.json", json.dumps({"failed": 0}))
        items = [
            _util.evidence("trace", "trace.json"),
            _util.evidence("test", "test.py"),
            _util.evidence("eval", "eval.json"),
        ]
        assessment = self.assess(_util.all_dimensions(items=items))
        self.assertEqual(sum(item.weight for item in assessment.dimensions), 100)
        self.assertEqual(assessment.level, "E3")
        self.assertEqual(assessment.score, 85)
        self.assertEqual(assessment.confidence, 0.8)
        self.assertEqual(len(assessment.dimensions), 8)

    def test_missing_evidence_file_is_reported(self):
        assessment = self.assess(
            {"outcome": _util.dimension("checked", [_util.evidence("trace", "nope.json")])}
        )
        self.assertIn("evidence_missing", [reason.code for reason in assessment.dimension("outcome").reasons])

    def test_output_is_deterministic(self):
        self._write("trace.json", "{}")
        dimensions = {"outcome": _util.dimension("checked", [_util.evidence("trace", "trace.json")])}
        first = json.dumps(to_dict(self.assess(dimensions)), ensure_ascii=False, sort_keys=True)
        second = json.dumps(to_dict(self.assess(dimensions)), ensure_ascii=False, sort_keys=True)
        self.assertEqual(first, second)
        self.assertNotIn(str(self.root), first)

    def test_next_action_points_to_the_weakest_dimension(self):
        assessment = self.assess({"context": _util.dimension("context claim")})
        payload = to_dict(assessment)
        self.assertEqual(payload["next_action"]["priority"], 1)
        self.assertEqual(payload["next_action"]["dimension"], "outcome")
        self.assertEqual(payload["next_action"]["reason_code"], "claim_missing")
        self.assertTrue(payload["next_action"]["command"])


class GateTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        contract = _parse(
            _util.contract_payload(
                _util.all_dimensions(items=[_util.evidence("trace", "t.json")])
            )
        )
        _util.write_text(self.root / "t.json", "{}")
        self.assessment = assess(self.root, contract)

    def tearDown(self):
        self._tmp.cleanup()

    def test_gate_inactive_by_default(self):
        gate = evaluate_gate(self.assessment)
        self.assertFalse(gate["active"])
        self.assertIsNone(gate["passed"])

    def test_gate_passes_at_or_below_level(self):
        self.assertEqual(self.assessment.level, "E2")
        gate = evaluate_gate(self.assessment, min_level="E2", min_score=20)
        self.assertTrue(gate["passed"])

    def test_gate_fails_above_level(self):
        gate = evaluate_gate(self.assessment, min_level="E3")
        self.assertFalse(gate["passed"])
        self.assertTrue(gate["reasons"])

    def test_gate_fails_below_score(self):
        gate = evaluate_gate(self.assessment, min_score=self.assessment.score + 1)
        self.assertFalse(gate["passed"])


if __name__ == "__main__":
    unittest.main()
