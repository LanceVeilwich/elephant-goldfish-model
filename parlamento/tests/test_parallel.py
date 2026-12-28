"""Exercise the native transport without spending native model calls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from parlamento.provider import main, Dispatch, Blocked


class BatchTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "state"
        self.names = [f"agent:{i}" for i in range(12)]
        self.config = dict(draft="original", max_rounds=5, max_calls=420,
            max_tokens=4200, panel=dict(cap=10, parallelism=12, accounting="reservation",
                isolation={"fork_turns": "none"}, probe_task="probe", probe_passed=True,
                scopes={n: dict(persona=str(Path(__file__).resolve()), files=[])
                        for n in self.names}))

    def step(self, action="next", **data):
        try:
            return main(self.path, action, data)
        except Dispatch as exc:
            return exc.args[0]["batch"]

    def send(self, job, output):
        self.step("submit", **job, completed=True, reads_verified=True,
                  task_id=job["key"], output=output)

    def test_atomic_budget(self):
        self.config["max_tokens"] = 119
        self.assertRaises(Blocked, self.step, "init", **self.config)
        state = json.loads(self.path.read_text())
        self.assertEqual((state["tasks"], state["calls"], state["reserved_tokens"]), ({}, 0, 0))

    def test_partial_restart(self):
        self.config["panel"]["parallelism"] = 5
        batch = self.step("init", **self.config)
        self.assertEqual(len(batch), 5)
        self.send(batch[-1], [])
        self.assertRaises(Blocked, self.step)
        self.assertEqual(self.step("pending"), batch[:-1])
        self.assertRaises(Blocked, self.send, batch[-1], [])
        for job in batch[:-1]:
            self.send(job, [])
        for n in (5, 2):
            batch = self.step()
            self.assertEqual(len(batch), n)
            for job in reversed(batch):
                self.send(job, [])
        self.assertEqual(len(self.step()[0]["request"]["reports"]), 12)

    def test_invalid_width(self):
        for width in (True, 0, 13, 1.5):
            self.config["panel"]["parallelism"] = width
            self.assertRaises(Blocked, self.step, "init", **self.config)
            self.assertFalse(self.path.exists())

    def test_five_rounds(self):
        batch = self.step("init", **self.config)
        for number in range(5):
            for phase in ("blind", "reconsider", "questions", "answer", "answer", "answer"):
                self.assertEqual(len(batch), 12)
                for job in reversed(batch):
                    req = job["request"]
                    self.assertEqual(req["phase"].split("-")[0], phase)
                    who = req["reviewer"]
                    out = []
                    if phase == "blind":
                        self.assertNotIn("reports", req)
                    elif phase == "questions":
                        start = self.names.index(who)
                        out = [[self.names[(start+i) % 12], f"{who}/{i}"] for i in (1, 2, 3)]
                    elif phase == "answer":
                        self.assertTrue(req["question"].startswith(req["sender"] + "/"))
                        out = who + " " + req["question"]
                    self.send(job, out)
                batch = self.step()
            self.assertEqual(batch["status"], "synthesis")
            self.assertEqual(len(batch["answers"]), 36)
            for key, (_, recipient, question) in batch["questions"].items():
                self.assertEqual(batch["answers"][key], recipient + " " + question)
            candidate = f"revision-{number}"
            jobs = self.step("audit", candidate=candidate)
            self.assertEqual(len(jobs), 12)
            for job in reversed(jobs):
                who = job["request"]["reviewer"]
                findings = [dict(id="open", reviewer=who, severity="Blocker", detail="gap")]
                self.send(job, dict(findings=findings if who == self.names[0] else [], closures={}))
            verdict = self.step("audit", candidate=candidate)
            self.assertEqual(verdict["status"], "BLOCKED")
            self.assertEqual(len(verdict["open"]), number+1)
            if number < 4:
                batch = self.step("reopen", draft=candidate)
        self.assertRaises(Blocked, self.step, "reopen", draft="six")
        state = json.loads(self.path.read_text())
        self.assertEqual((len(state["tasks"]), state["reserved_tokens"]), (420, 4200))

    def test_first_checkpoint_is_resumable(self):
        from unittest.mock import patch
        from parlamento.orchestrator import Session
        save = Session.save

        def interrupt(session):
            save(session)
            raise InterruptedError

        with patch.object(Session, "save", interrupt):
            self.assertRaises(InterruptedError, self.step, "init", **self.config)
        self.assertEqual(len(self.step()), 12)

    def test_enforced_requires_native_cap(self):
        self.config["panel"]["accounting"] = "enforced"
        self.assertRaises(Blocked, self.step, "init", **self.config)
        self.assertFalse(self.path.exists())
        self.config["panel"]["host_cap_verified"] = True
        batch = self.step("init", **self.config)
        self.assertTrue(all(j["request"]["max_total_tokens"] == 10 for j in batch))
        for used in (None, 11):
            self.assertRaises(Blocked, self.step, "submit", **batch[0],
                completed=True, reads_verified=True, task_id="test", tokens=used, output=[])
        self.assertEqual(len(self.step("pending")), 12)

    def test_legacy_enforced_checkpoint(self):
        self.step("init", **self.config)
        state = json.loads(self.path.read_text())
        state["panel"]["accounting"] = "enforced"
        self.path.write_text(json.dumps(state))
        for action in ("pending", "next"):
            self.assertRaisesRegex(Blocked, "verified hard", self.step, action)

    def test_unfunded_reopen_preserves_decision(self):
        self.config["max_calls"] = 48
        batch = self.step("init", **self.config)
        for _ in range(3):
            for job in batch:
                self.send(job, [])
            batch = self.step()
        jobs = self.step("audit", candidate="candidate")
        for job in jobs:
            item = dict(id="x", reviewer=job["request"]["reviewer"],
                        severity="Blocker", detail="gap")
            self.send(job, dict(findings=[item], closures={}))
        self.assertEqual(self.step("audit", candidate="candidate")["status"], "BLOCKED")
        before = self.path.read_bytes()
        self.assertRaises(Blocked, self.step, "reopen", draft="new draft")
        self.assertEqual(self.path.read_bytes(), before)
