import unittest

import _helper  # noqa: F401
from agent import Scenario, build_outcome, build_trace, replay_trace, run_agent


class OutcomeContractTests(unittest.TestCase):
    def test_completed_run_has_machine_checkable_success(self):
        result = run_agent(Scenario("outcome_happy"))
        trace = build_trace(result.state)
        outcome = build_outcome(result.state, replay_trace(trace, result.status), trace, result.scenario)
        self.assertEqual(outcome["schema"], "agent-ros.outcome.v1")
        self.assertTrue(outcome["success"])
        self.assertEqual(outcome["terminal"], "completed")
        self.assertTrue(all(item["ok"] for item in outcome["conditions"]))

    def test_escalated_run_is_terminal_but_not_success(self):
        result = run_agent(Scenario("outcome_escalated", permanent_failure="fetch_docs"))
        trace = build_trace(result.state)
        outcome = build_outcome(result.state, replay_trace(trace, result.status), trace, result.scenario)
        self.assertEqual(outcome["terminal"], "escalated")
        self.assertFalse(outcome["success"])
        terminal_condition = [item for item in outcome["conditions"] if item["id"] == "terminal_is_allowed"][0]
        self.assertTrue(terminal_condition["ok"])
        self.assertEqual(outcome["escalation"]["reason"], "permanent_failure")


if __name__ == "__main__":
    unittest.main()
