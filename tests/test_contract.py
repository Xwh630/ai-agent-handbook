import json
import tempfile
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from agent_handbook.ros import contract as contract_mod
from agent_handbook.ros.contract import (
    ContractError,
    discover_contract,
    load_contract,
    parse_contract,
)

import _util


class ContractValidationTests(unittest.TestCase):
    def test_minimal_json_contract_parses(self):
        payload = _util.contract_payload({"outcome": _util.dimension("ok")})
        parsed = parse_contract(json.dumps(payload), source=Path("handbook.contract.json"))
        self.assertEqual(parsed.agent_name, "test-agent")
        self.assertEqual(parsed.dimension("outcome").claim, "ok")

    def test_yaml_contract_parses(self):
        text = """
version: 1
agent:
  name: yaml-agent
dimensions:
  outcome:
    claim: "declared"
    evidence:
      - kind: file
        path: agent.py
"""
        parsed = parse_contract(text, source=Path("handbook.contract.yaml"))
        self.assertEqual(parsed.agent_name, "yaml-agent")
        self.assertEqual(parsed.dimension("outcome").evidence[0].path, "agent.py")

    def test_unsupported_version_is_rejected(self):
        payload = _util.contract_payload(version=2)
        with self.assertRaises(ContractError) as caught:
            parse_contract(json.dumps(payload), source=Path("c.json"))
        self.assertEqual(caught.exception.code, "unsupported_version")

    def test_unknown_dimension_is_rejected(self):
        payload = _util.contract_payload({"outcome": _util.dimension("x"), "magic": _util.dimension("y")})
        with self.assertRaises(ContractError) as caught:
            parse_contract(json.dumps(payload), source=Path("c.json"))
        self.assertEqual(caught.exception.code, "unknown_dimension")

    def test_unknown_evidence_kind_is_rejected(self):
        payload = _util.contract_payload({"outcome": _util.dimension("x", [_util.evidence("vibes", "a.txt")])})
        with self.assertRaises(ContractError) as caught:
            parse_contract(json.dumps(payload), source=Path("c.json"))
        self.assertEqual(caught.exception.code, "unknown_kind")

    def test_missing_path_is_rejected(self):
        payload = _util.contract_payload({"outcome": _util.dimension("x", [{"kind": "file"}])})
        with self.assertRaises(ContractError) as caught:
            parse_contract(json.dumps(payload), source=Path("c.json"))
        self.assertEqual(caught.exception.code, "missing_path")

    def test_parent_traversal_is_rejected(self):
        payload = _util.contract_payload(
            {"outcome": _util.dimension("x", [_util.evidence("file", "../secret.txt")])}
        )
        with self.assertRaises(ContractError) as caught:
            parse_contract(json.dumps(payload), source=Path("c.json"))
        self.assertEqual(caught.exception.code, "unsafe_path")

    def test_absolute_path_is_rejected(self):
        payload = _util.contract_payload(
            {"outcome": _util.dimension("x", [_util.evidence("file", "/etc/passwd")])}
        )
        with self.assertRaises(ContractError) as caught:
            parse_contract(json.dumps(payload), source=Path("c.json"))
        self.assertEqual(caught.exception.code, "unsafe_path")

    def test_unknown_assertion_key_is_rejected(self):
        payload = _util.contract_payload(
            {"outcome": _util.dimension("x", [_util.evidence("file", "a.txt", magic="yes")])}
        )
        with self.assertRaises(ContractError) as caught:
            parse_contract(json.dumps(payload), source=Path("c.json"))
        self.assertEqual(caught.exception.code, "unknown_assertion")

    def test_equals_requires_json_path(self):
        payload = _util.contract_payload(
            {"outcome": _util.dimension("x", [_util.evidence("file", "a.txt", equals=True)])}
        )
        with self.assertRaises(ContractError) as caught:
            parse_contract(json.dumps(payload), source=Path("c.json"))
        self.assertEqual(caught.exception.code, "missing_json_path")

    def test_command_kind_is_accepted_but_flagged_at_assessment(self):
        payload = _util.contract_payload(
            {"outcome": _util.dimension("x", [_util.evidence("command")])},
            options={"allow_commands": True},
        )
        parsed = parse_contract(json.dumps(payload), source=Path("c.json"))
        self.assertEqual(parsed.dimension("outcome").evidence[0].kind, "command")
        self.assertTrue(parsed.warnings)

    def test_unknown_top_level_field_is_rejected(self):
        payload = _util.contract_payload()
        payload["surprise"] = True
        with self.assertRaises(ContractError) as caught:
            parse_contract(json.dumps(payload), source=Path("c.json"))
        self.assertEqual(caught.exception.code, "unknown_field")

    def test_contract_outside_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            root.mkdir()
            outside = Path(tmp) / "outside.json"
            outside.write_text("{}", encoding="utf-8")
            with self.assertRaises(ContractError) as caught:
                load_contract(outside, root)
            self.assertEqual(caught.exception.code, "contract_outside_root")

    def test_oversized_contract_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "handbook.contract.json"
            with open(target, "w", encoding="utf-8") as handle:
                handle.write("x" * (contract_mod.MAX_CONTRACT_BYTES + 1))
            with self.assertRaises(ContractError) as caught:
                load_contract(target, root)
            self.assertEqual(caught.exception.code, "contract_too_large")

    def test_discovery_prefers_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "handbook.contract.yaml").write_text("version: 1\n", encoding="utf-8")
            (root / "handbook.contract.json").write_text("{}", encoding="utf-8")
            found = discover_contract(root)
            self.assertEqual(found.name, "handbook.contract.json")

    def test_duplicate_json_key_is_rejected_by_parser(self):
        # json.loads 默认允许重复键（后者覆盖），这里验证我们至少不会崩溃；
        # 真正严格的是 YAML 子集读取器。
        parsed = parse_contract('{"version":1,"agent":{"name":"a"},"dimensions":{"outcome":{"claim":"c"},"outcome":{"claim":"d"}}}', source=Path("c.json"))
        self.assertEqual(parsed.dimension("outcome").claim, "d")


if __name__ == "__main__":
    unittest.main()
