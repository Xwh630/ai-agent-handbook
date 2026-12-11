import json
import tempfile
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from agent_handbook.ros.assess import assess, to_dict
from agent_handbook.ros.contract import parse_contract
from agent_handbook.ros.render import to_markdown, to_terminal

import _util


class RenderTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        _util.write_text(
            self.root / "trace.json",
            json.dumps({"events": [{"seq": 1}], "totals": {"event_count": 1}}),
        )
        payload = _util.contract_payload(
            _util.all_dimensions(
                claim="documented claim",
                items=[_util.evidence("trace", "trace.json")],
            )
        )
        contract = parse_contract(json.dumps(payload), source=Path("handbook.contract.json"))
        self.assessment = assess(self.root, contract)

    def tearDown(self):
        self._tmp.cleanup()

    def test_detailed_markdown_contains_evidence_and_disclaimer(self):
        text = to_markdown(self.assessment, detailed=True)
        self.assertIn("逐维度证据", text)
        self.assertIn("trace.json", text)
        self.assertIn("不执行仓库提供的命令", text)
        self.assertNotIn(str(self.root), text)

    def test_terminal_has_no_absolute_paths(self):
        text = to_terminal(self.assessment)
        self.assertIn("Agent ROS", text)
        self.assertNotIn(str(self.root), text)

    def test_markdown_is_deterministic(self):
        gate = {"active": True, "min_level": "E2", "min_score": None, "passed": True, "reasons": []}
        self.assertEqual(
            to_markdown(self.assessment, gate, detailed=True),
            to_markdown(self.assessment, gate, detailed=True),
        )
        self.assertEqual(
            json.dumps(to_dict(self.assessment, gate), ensure_ascii=False, sort_keys=True),
            json.dumps(to_dict(self.assessment, gate), ensure_ascii=False, sort_keys=True),
        )

    def test_missing_contract_report_explains_e0(self):
        missing = assess(self.root, None)
        text = to_markdown(missing, detailed=True)
        self.assertIn("没有找到", text)
        self.assertIn("E0", text)


if __name__ == "__main__":
    unittest.main()
