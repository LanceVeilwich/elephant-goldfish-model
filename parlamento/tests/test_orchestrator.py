import tempfile
import unittest
from pathlib import Path
from parlamento.orchestrator import Adapter, Session, Blocked

class FakeHost:
    fresh_context_verified = True
    def __init__(self):
        self.payloads = []
    def run(self, payload, max_tokens):
        self.payloads.append(payload)
        phase = payload["phase"]
        output = []
        if phase == "questions" and payload["reviewer"] == "a":
            output = [["b", "why?"]]
        if phase.startswith("answer"):
            output = "because"
        return dict(completed=True, task_id=str(len(self.payloads)), output=output, tokens=1)

class IntegrationTests(unittest.TestCase):
    def test_round_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "session.json"
            s = Session(path, ["a","b","c"], "V0", 30, 2, 300)
            h = FakeHost()
            a = Adapter(s, h, 10)
            self.assertEqual(a.run_round().phase, "synthesis")
            self.assertTrue(all("reports" not in p for p in h.payloads if p["phase"] == "blind"))
            self.assertEqual(len(h.payloads), 10)
            s = Session.load(path)
            Adapter(s,h,10).run_round()
            self.assertEqual(len(h.payloads), 10)
            s.start_round("V1")
            Adapter(s,h,10).run_round()
            self.assertEqual(len(s.data["rounds"]), 2)
            with self.assertRaises(Blocked):
                s.start_round("V2")

    def test_budget_and_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = Session(Path(tmp)/"s.json", ["a","b","c"], "V0", 1, 1, 10)
            with self.assertRaises(Blocked):
                Adapter(s, object(), 10)
            h = FakeHost()
            with self.assertRaises(Blocked):
                Adapter(s,h,10).run_round()
            self.assertEqual(len(h.payloads), 1)

    def test_pending_blocks_replay(self):
        class Failing(FakeHost):
            def run(self, payload, max_tokens):
                raise RuntimeError("lost connection")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"s.json"
            s = Session(path, ["a","b","c"], "V0", 20, 1, 200)
            with self.assertRaises(RuntimeError):
                Adapter(s,Failing(),10).run_round()
            h = FakeHost()
            with self.assertRaises(Blocked):
                Adapter(Session.load(path),h,10).run_round()
            self.assertEqual(h.payloads, [])
