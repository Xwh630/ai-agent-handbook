import json
import tempfile
import unittest
from pathlib import Path

import _helper  # noqa: F401
from agent import CHECKPOINT_SCHEMA, PermanentError, Scenario, run_agent


class DurableStateTests(unittest.TestCase):
    def test_checkpoint_roundtrip_and_resume(self):
        with tempfile.TemporaryDirectory(prefix="ros-state-") as tmp:
            path = Path(tmp) / "state.json"
            first = run_agent(Scenario("resume_case"), checkpoint_path=path, stop_after=2)
            self.assertEqual(first.status, "paused")
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["schema"], CHECKPOINT_SCHEMA)
            self.assertEqual(payload["completed_steps"], ["plan", "fetch_docs"])
            tokens_before = first.state["tokens_used"]

            second = run_agent(Scenario("resume_case", resume=True), checkpoint_path=path)
            self.assertTrue(second.resumed)
            self.assertEqual(second.status, "completed")
            self.assertGreaterEqual(second.state["tokens_used"], tokens_before)
            seqs = [event["seq"] for event in second.trace]
            self.assertEqual(seqs, list(range(1, len(seqs) + 1)))

    def test_checkpoint_schema_mismatch_is_permanent(self):
        with tempfile.TemporaryDirectory(prefix="ros-state-") as tmp:
            path = Path(tmp) / "state.json"
            path.write_text(json.dumps({"schema": "wrong"}), encoding="utf-8")
            with self.assertRaises(PermanentError):
                run_agent(Scenario("resume_bad", resume=True), checkpoint_path=path)


if __name__ == "__main__":
    unittest.main()
