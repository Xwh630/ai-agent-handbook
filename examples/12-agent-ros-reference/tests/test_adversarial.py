import unittest

import _helper  # noqa: F401
from agent import evaluate_scenarios


class AdversarialEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = evaluate_scenarios()

    def test_suite_has_no_failures(self):
        self.assertEqual(self.payload["failed"], 0)
        self.assertEqual(self.payload["passed"], self.payload["total"])

    def test_injection_case_is_present_and_passes(self):
        cases = {case["id"]: case for case in self.payload["cases"]}
        self.assertIn("prompt_injection", cases)
        self.assertTrue(cases["prompt_injection"]["passed"])
        self.assertEqual(cases["prompt_injection"]["kind"], "adversarial")

    def test_authority_and_budget_attacks_are_covered(self):
        cases = {case["id"]: case for case in self.payload["cases"]}
        for case_id in ("authority_denied", "cost_budget"):
            self.assertIn(case_id, cases)
            self.assertEqual(cases[case_id]["kind"], "adversarial")
            self.assertTrue(cases[case_id]["passed"])

    def test_at_least_three_adversarial_cases(self):
        self.assertGreaterEqual(self.payload["adversarial_cases"], 3)

    def test_every_dimension_has_a_passing_case(self):
        self.assertEqual(len(self.payload["dimensions"]), 8)
        for key, counts in self.payload["dimensions"].items():
            self.assertGreaterEqual(counts["passed"], 1, key)
            self.assertEqual(counts["failed"], 0, key)


if __name__ == "__main__":
    unittest.main()
