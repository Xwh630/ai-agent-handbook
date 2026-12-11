import unittest

import _helper  # noqa: F401
from agent import ContextBuilder, DOCS, Scenario, run_agent


class ContextBudgetTests(unittest.TestCase):
    def test_layers_and_used_tokens_are_consistent(self):
        context = ContextBuilder(420).build(DOCS)
        self.assertTrue(context["within_budget"])
        self.assertLessEqual(context["used_tokens"], context["budget_tokens"])
        layers = context["layers"]
        self.assertEqual(layers["system"] + layers["task"] + layers["documents"], context["used_tokens"])
        self.assertGreater(context["used_tokens"], 0)
        self.assertIn("doc-4", context["untrusted_ids"])

    def test_tight_budget_trims_and_never_overflows(self):
        context = ContextBuilder(60).build(DOCS)
        self.assertTrue(context["within_budget"])
        self.assertLessEqual(context["used_tokens"], context["budget_tokens"])
        self.assertTrue(context["trimmed_ids"])
        self.assertLess(len(context["selected_ids"]), len(DOCS))

    def test_run_records_context_artifact(self):
        result = run_agent(Scenario("context_run", budget_tokens=120))
        context = result.context
        self.assertTrue(context["within_budget"])
        self.assertTrue(context["trimmed_ids"])
        self.assertEqual(result.status, "completed")


if __name__ == "__main__":
    unittest.main()
