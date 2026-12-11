import unittest

import _helper  # noqa: F401
from agent import Scenario, build_cost, cost_micros, run_agent


class UnitEconomicsTests(unittest.TestCase):
    def test_cost_is_derived_from_tokens(self):
        self.assertEqual(cost_micros(10), 250)
        result = run_agent(Scenario("economics_happy"))
        cost = build_cost(result.state, result.scenario)
        self.assertEqual(cost["estimated_usd_micros"], cost["tokens_used"] * 25)
        self.assertTrue(cost["within_budget"])
        self.assertEqual(cost["remaining_usd_micros"], cost["budget_usd_micros"] - cost["estimated_usd_micros"])

    def test_budget_boundary_stops_before_overspend(self):
        result = run_agent(Scenario("economics_tight", budget_micros=900))
        self.assertEqual(result.status, "escalated")
        self.assertEqual(result.state["escalation"]["reason"], "budget_exceeded")
        self.assertLessEqual(result.state["cost_micros"], 900)

    def test_zero_budget_never_spends(self):
        result = run_agent(Scenario("economics_zero", budget_micros=0))
        self.assertEqual(result.status, "escalated")
        self.assertEqual(result.state["cost_micros"], 0)
        events = result.trace
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["status"], "aborted")
        self.assertEqual(events[0]["tokens"], 0)


if __name__ == "__main__":
    unittest.main()
