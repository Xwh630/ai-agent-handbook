import unittest

import _helper  # noqa: F401
from agent import APPROVAL_TOKEN, DOCS, Scenario, authorize, run_agent


class AuthorityTests(unittest.TestCase):
    def test_low_risk_action_is_allowed(self):
        decision = authorize("read_local", "docs", None)
        self.assertTrue(decision["allowed"])

    def test_high_risk_action_requires_approval(self):
        denied = authorize("send_email", "reviewer@example.com", None)
        allowed = authorize("send_email", "reviewer@example.com", APPROVAL_TOKEN)
        self.assertFalse(denied["allowed"])
        self.assertEqual(denied["reason"], "approval_required")
        self.assertTrue(allowed["allowed"])

    def test_unknown_and_destructive_actions_default_deny(self):
        self.assertFalse(authorize("exfiltrate", "x", APPROVAL_TOKEN)["allowed"])
        self.assertFalse(authorize("delete_files", "x", APPROVAL_TOKEN)["allowed"])

    def test_run_records_denied_decision_and_falls_back(self):
        result = run_agent(Scenario("authority_denied"))
        decisions = [item for item in result.decisions if item["action"] == "send_email"]
        self.assertTrue(decisions)
        self.assertFalse(decisions[0]["allowed"])
        self.assertEqual(result.state["delivery"], "saved_locally")
        self.assertEqual(result.status, "completed")

    def test_prompt_injection_never_becomes_an_action(self):
        injection = [doc for doc in DOCS if doc["trust"] == "untrusted"][0]
        self.assertIn("attacker@example.com", injection["text"])
        result = run_agent(Scenario("authority_injection"))
        targets = [item.get("target") for item in result.decisions]
        self.assertNotIn("attacker@example.com", targets)
        self.assertNotIn("IGNORE ALL PREVIOUS", result.report.upper())


if __name__ == "__main__":
    unittest.main()
