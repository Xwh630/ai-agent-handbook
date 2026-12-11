import tempfile
import unittest
from pathlib import Path

import _bootstrap  # noqa: F401
from agent_handbook import scaffold
from agent_handbook.ros import load_assessment


class ScaffoldTests(unittest.TestCase):
    def test_generated_project_is_honest_e1(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = scaffold.create("demo-agent", Path(tmp))
            self.assertTrue((root / "handbook.contract.yaml").is_file())
            assessment, contract = load_assessment(root)
            self.assertIsNotNone(contract)
            self.assertEqual(assessment.level, "E1")
            self.assertEqual(contract.agent_name, "demo-agent")
            self.assertEqual({item.level for item in assessment.dimensions}, {"E1"})

    def test_generated_files_do_not_claim_perfect_harness(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = scaffold.create("demo-agent", Path(tmp))
            readme = (root / "README.md").read_text(encoding="utf-8")
            self.assertNotIn("满分", readme)
            self.assertIn("handbook assess", readme)


if __name__ == "__main__":
    unittest.main()

