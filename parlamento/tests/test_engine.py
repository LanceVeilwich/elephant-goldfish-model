import unittest
from parlamento.engine import Round, approval_gate

class TestRound(unittest.TestCase):
    def test_barriers_and_questions(self):
        r = Round(("a", "b", "c"))
        with self.assertRaises(ValueError):
            r.exchange()
        for a in r.reviewers:
            r.report(a, [])
        r.exchange()
        for a in r.reviewers:
            r.revise(a, [])
        r.debate()
        for _ in range(3):
            key = r.ask("a", "b", "why?")
            r.answer(key, "b", "evidence")
        with self.assertRaises(ValueError):
            r.ask("a", "c", "fourth")
        r.seal()
        self.assertEqual(r.phase, "synthesis")

    def test_blocker(self):
        f = {"severity": "Blocker", "status": "verified_fixed"}
        self.assertEqual(approval_gate([f], True, True), "BLOCKED")
        f["closure_evidence"] = "test result"
        self.assertEqual(approval_gate([f], True, False), "AWAITING_HUMAN")
        self.assertEqual(approval_gate([f], True, True), "APPROVED")
        self.assertEqual(approval_gate([], False, True), "BLOCKED")
