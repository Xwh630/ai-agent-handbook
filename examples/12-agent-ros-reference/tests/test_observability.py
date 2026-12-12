import copy
import unittest

import _helper  # noqa: F401
from agent import Scenario, build_trace, replay_trace, run_agent


class ObservabilityTests(unittest.TestCase):
    def setUp(self):
        result = run_agent(Scenario("observability"))
        self.trace = build_trace(result.state)
        self.terminal = result.status

    def test_valid_trace_replays(self):
        report = replay_trace(self.trace, self.terminal)
        self.assertTrue(report["ok"], report["errors"])
        self.assertEqual(report["event_count"], len(self.trace["events"]))

    def test_broken_sequence_is_detected(self):
        broken = copy.deepcopy(self.trace)
        broken["events"][1]["seq"] = 99
        self.assertFalse(replay_trace(broken, self.terminal)["ok"])

    def test_token_total_mismatch_is_detected(self):
        broken = copy.deepcopy(self.trace)
        broken["totals"]["tokens"] += 1
        self.assertFalse(replay_trace(broken, self.terminal)["ok"])

    def test_terminal_mismatch_is_detected(self):
        report = replay_trace(self.trace, "escalated")
        self.assertFalse(report["ok"])

    def test_missing_event_field_is_detected(self):
        broken = copy.deepcopy(self.trace)
        del broken["events"][0]["detail"]
        self.assertFalse(replay_trace(broken, self.terminal)["ok"])


if __name__ == "__main__":
    unittest.main()
