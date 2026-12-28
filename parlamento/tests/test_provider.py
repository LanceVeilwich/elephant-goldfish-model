import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from parlamento.provider import main, Dispatch, Blocked


class ProviderTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "session.json"
        self.proof = self.path.with_name("result.txt")
        self.proof.write_bytes(b"test A passed")
        self.config = dict(draft="v0", max_calls=21, max_rounds=1, max_tokens=2100,
            panel=dict(cap=100, accounting="reservation", probe_passed=True,
                       probe_task="probe", isolation={"fork_turns": "none"},
                       scopes={k: dict(persona=str(Path(__file__).resolve()), files=[])
                               for k in "abc"}))

    def step(self, action, **data):
        try:
            return main(self.path, action, data)
        except Dispatch as pause:
            return pause.args[0]

    def send(self, job, output, **overrides):
        receipt = dict(key=job["key"], digest=job["digest"], completed=True,
                       task_id=job["key"], reads_verified=True, output=output)
        self.step("submit", **{**receipt, **overrides})

    def test_recovery(self):
        job = self.step("init", **self.config)
        self.assertEqual([job], self.step("pending"))
        self.assertRaises(Blocked, self.step, "next")
        for bad in [dict(digest="other"), dict(reads_verified=False), dict(tokens=101)]:
            self.assertRaises(Blocked, self.send, job, [], **bad)
        self.send(job, [])
        self.assertRaises(Blocked, self.send, job, [])
        self.assertEqual(self.step("next")["key"], "1:blind:b")

    def test_budget(self):
        self.config["max_tokens"] = 100
        self.send(self.step("init", **self.config), [])
        self.assertRaises(Blocked, self.step, "next")

    def cycle(self, new=False):
        job = self.step("init", **self.config)
        finding = dict(id="1", reviewer="a", severity="Blocker", detail="missing A")
        while "key" in job:
            r = job["request"]
            out = []
            if job["key"] == "1:blind:a":
                out = [finding]
            if job["key"] == "1:questions:a":
                self.assertRaises(Blocked, self.send, job, [["b", "why"]] * 4)
                out = [["b", "why"]]
            if r["phase"].startswith("answer-"):
                out = "because"
            self.send(job, out)
            job = self.step("next")
        self.assertEqual(job["answers"], {1: "because"})
        for who in "abc":
            job = self.step("audit", candidate="v1")
            req = job["request"]
            key, = req["critical"]
            closures = {}
            if who == "b":
                closures[key] = dict(revision=req["revision"], status="verified_fixed",
                    test_result="PASS", reason="verified A", evidence=self.proof.name,
                    sha256=hashlib.sha256(self.proof.read_bytes()).hexdigest())
            self.send(job, dict(closures=closures, findings=[finding] if new and who == "a" else []))
        return self.step("audit", candidate="v1")

    def test_approval(self):
        result = self.cycle()
        self.assertEqual(result["status"], "AWAITING_HUMAN")
        self.assertRaises(Blocked, self.step, "audit", candidate="v2", approval=result["token"])
        approved = self.step("audit", candidate="v1", approval=result["token"])
        self.assertEqual(approved["status"], "APPROVED")
        self.proof.write_bytes(b"changed")
        self.assertRaises(Blocked, self.step, "audit", candidate="v1", approval=result["token"])

    def test_new_blocker(self):
        self.assertEqual(self.cycle(True)["status"], "BLOCKED")
        self.assertRaises(Blocked, self.step, "reopen", draft="v2")

    def configure_routes(self):
        self.config["panel"].update(catalog={"first": ["max"], "second": ["high"]},
            routing=dict(blind=dict(model="first", effort="max"),
                         review=dict(model="second", effort="high")))

    def test_unsupported_effort_fails_before_creation(self):
        self.configure_routes()
        self.config["panel"]["routing"]["blind"]["effort"] = "unsupported"
        self.assertRaises(Blocked, self.step, "init", **self.config)
        self.assertFalse(self.path.exists())

    def test_model_transition_and_mismatch(self):
        self.configure_routes()
        routes = self.config["panel"]["routing"]
        job = self.step("init", **self.config)
        self.assertRaises(Blocked, self.send, job, [])
        for bad in (dict(model="second"), dict(effort="high")):
            self.assertRaises(Blocked, self.send, job, [], requested=routes["blind"], **bad)
        for who in "abc":
            self.assertEqual(job["request"]["selection"], routes["blind"])
            self.send(job, [], requested=routes["blind"])
            job = self.step("next")
        self.assertEqual(job["request"]["selection"], routes["review"])
