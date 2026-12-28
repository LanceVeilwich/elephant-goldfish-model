"""Host-neutral orchestration; the host must supply verified native execution."""
import copy
import json
import os
import tempfile
from pathlib import Path
from .engine import Round
from .storage import restore

class Blocked(RuntimeError):
    pass

class Session:
    def __init__(self, path, reviewers, draft, max_calls, max_rounds, max_tokens, *, panel=None):
        self.path = Path(path)
        if self.path.exists():
            raise FileExistsError(self.path)
        if any(type(x) is not int or x <= 0 for x in (max_calls, max_rounds, max_tokens)):
            raise ValueError("positive integer budgets required")
        Round(tuple(reviewers))
        self.data = dict(version=1, reviewers=list(reviewers), drafts=[draft],
                         rounds=[], tasks={}, max_calls=max_calls,
                         max_rounds=max_rounds, max_tokens=max_tokens,
                         calls=0, reserved_tokens=0)
        if panel is not None:
            self.data["panel"] = panel
        self.save()

    @classmethod
    def load(cls, path):
        obj = cls.__new__(cls)
        obj.path = Path(path)
        obj.data = json.loads(obj.path.read_text(encoding="utf-8"))
        if obj.data["version"] != 1:
            raise ValueError("unsupported session")
        for record in obj.data["rounds"]:
            restore(record)
        return obj

    def save(self):
        payload = json.dumps(self.data, ensure_ascii=False, allow_nan=False)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".session-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(payload)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def start_round(self, draft=None):
        d = self.data
        if len(d["rounds"]) >= d["max_rounds"]:
            raise Blocked("round budget exhausted")
        if d["rounds"]:
            if d["rounds"][-1]["phase"] != "synthesis" or draft is None:
                raise Blocked("previous round incomplete or draft missing")
            d["drafts"].append(draft)
        elif draft is not None:
            raise ValueError("initial draft already frozen")
        self.checkpoint(Round(tuple(d["reviewers"])), new=True)

    def checkpoint(self, r, new=False):
        record = json.loads(json.dumps(dict(version=1, reviewers=r.reviewers,
            reports=r.reports, revised=r.revised, questions=r.questions,
            answers=r.answers, phase=r.phase)))
        restore(record)
        if new:
            self.data["rounds"].append(record)
        else:
            self.data["rounds"][-1] = record
        self.save()

class Adapter:
    """Backend contract: fresh_context_verified, run(payload, max_tokens).
    run returns dict(task_id, completed, output, tokens).
    Backend must enforce token cap including input and output, and use fresh
    native context for every call. No backend is bundled.
    """
    def __init__(self, session, backend, tokens_per_call):
        if getattr(backend, "fresh_context_verified", False) is not True:
            raise Blocked("fresh context not verified")
        if type(tokens_per_call) is not int or tokens_per_call <= 0:
            raise ValueError("invalid reservation")
        self.s, self.backend, self.cap = session, backend, tokens_per_call

    def call(self, key, payload):
        d = self.s.data
        tasks = d["tasks"]
        if key in tasks:
            t = tasks[key]
            if t["state"] == "complete":
                return copy.deepcopy(t["output"])
            raise Blocked("unresolved task; reconcile with host before resuming")
        if d["calls"] >= d["max_calls"] or d["reserved_tokens"] + self.cap > d["max_tokens"]:
            raise Blocked("execution budget exhausted")
        d["calls"] += 1
        d["reserved_tokens"] += self.cap
        tasks[key] = {"state": "pending", "reservation": self.cap}
        self.s.save()
        result = self.backend.run(copy.deepcopy(payload), self.cap)
        if not result.get("completed") or not result.get("task_id"):
            raise Blocked("host task incomplete")
        used = result.get("tokens")
        if type(used) is not int or not 0 <= used <= self.cap:
            raise Blocked("invalid or excessive host token usage")
        tasks[key].update(state="complete", task_id=result["task_id"],
                          output=result["output"], tokens=used)
        self.s.save()
        return copy.deepcopy(result["output"])

    def run_round(self):
        d = self.s.data
        if not d["rounds"]:
            self.s.start_round()
        r = restore(d["rounds"][-1])
        prefix = str(len(d["rounds"]))
        draft = d["drafts"][-1]
        def invoke(phase, reviewer, extra):
            return self.call(f"{prefix}:{phase}:{reviewer}",
                dict(phase=phase, reviewer=reviewer, draft=draft, **extra))
        if r.phase == "blind":
            for reviewer in r.reviewers:
                if reviewer not in r.reports:
                    r.report(reviewer, invoke("blind", reviewer, {}))
                    self.s.checkpoint(r)
            r.exchange()
            self.s.checkpoint(r)
        if r.phase == "reconsider":
            for reviewer in r.reviewers:
                if reviewer not in r.revised:
                    r.revise(reviewer, invoke("reconsider", reviewer, {"reports": r.reports}))
                    self.s.checkpoint(r)
            r.debate()
            self.s.checkpoint(r)
        if r.phase == "debate":
            for reviewer in r.reviewers:
                questions = invoke("questions", reviewer, {"reports": r.revised})
                existing = [q[1:] for q in r.questions.values() if q[0] == reviewer]
                proposed = [tuple(q) for q in questions]
                if len(proposed) > 3 or proposed[:len(existing)] != existing:
                    raise Blocked("invalid question list")
                for recipient, question in proposed[len(existing):]:
                    r.ask(reviewer, recipient, question)
                    self.s.checkpoint(r)
            for key, (sender, recipient, question) in r.questions.items():
                if key not in r.answers:
                    answer = invoke(f"answer-{key}", recipient,
                                    {"sender": sender, "question": question, "reports": r.revised})
                    r.answer(key, recipient, answer)
                    self.s.checkpoint(r)
            r.seal()
            self.s.checkpoint(r)
        return r
