import unittest

import _helper  # noqa: F401
from agent import MAX_RETRIES, Scenario, run_agent


class RecoveryTests(unittest.TestCase):
    def test_transient_failure_is_retried_and_recovered(self):
        result = run_agent(Scenario("recovery_transient", transient_failures={"fetch_docs": 1}))
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.state["retries"], 1)
        retries = [event for event in result.trace if event["action"] == "retry"]
        self.assertEqual(len(retries), 1)

    def test_permanent_failure_escalates_with_reason(self):
        result = run_agent(Scenario("recovery_permanent", permanent_failure="fetch_docs"))
        self.assertEqual(result.status, "escalated")
        self.assertEqual(result.state["escalation"]["reason"], "permanent_failure")

    def test_retries_are_capped(self):
        result = run_agent(
            Scenario("recovery_exhausted", transient_failures={"fetch_docs": MAX_RETRIES + 5})
        )
        self.assertEqual(result.status, "escalated")
        self.assertEqual(result.state["escalation"]["reason"], "retry_exhausted")
        self.assertEqual(result.state["escalation"]["attempts"], MAX_RETRIES + 1)

    def test_budget_overrun_escalates_before_spending(self):
        result = run_agent(Scenario("recovery_budget", budget_micros=900))
        self.assertEqual(result.status, "escalated")
        self.assertEqual(result.state["escalation"]["reason"], "budget_exceeded")
        self.assertLessEqual(result.state["cost_micros"], 900)


if __name__ == "__main__":
    unittest.main()
