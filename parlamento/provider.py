"""Resumable request/receipt transport for EGM direct dispatch."""
import hashlib
import json
import sys
from pathlib import Path

from .orchestrator import Adapter, Blocked, Session


def digest(value):
    raw = json.dumps(value, sort_keys=True, allow_nan=False, ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def require(ok, message):
    if not ok:
        raise Blocked(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def findings(items, reviewer):
    require(isinstance(items, list), "missing findings array")
    ids = set()
    for item in items:
        require(isinstance(item, dict) and text(item.get("id"))
                and item["id"] not in ids and item.get("reviewer") == reviewer
                and item.get("severity") in ("Blocker", "critical", "Major", "Nit")
                and text(item.get("detail")), "invalid finding")
        ids.add(item["id"])
    return items


def check_closure(key, c, critical, who, revision, directory):
    require(key in critical and who != critical[key]["reviewer"]
            and isinstance(c, dict) and c.get("revision") == revision
            and c.get("status") in ("verified_fixed", "verified_refuted")
            and c.get("test_result") == "PASS" and text(c.get("reason")),
            "invalid independent closure")
    name = c["evidence"]
    require(text(name) and Path(name).name == name, "unsafe evidence name")
    path = directory / name
    require(not path.is_symlink() and path.is_file(), "missing evidence")
    blob = path.read_bytes()
    require(blob.strip() and hashlib.sha256(blob).hexdigest() == c["sha256"],
            "evidence changed")


def check_accounting(panel):
    if panel["accounting"] == "enforced":
        require(panel.get("host_cap_verified") is True,
                "enforced requires a verified hard input and output limit on the host")


class Dispatch(Exception):
    """Pause execution until the host submits the requested native result."""


class DirectEGM(Adapter):
    """The skill owns native tools. Python owns barriers, reservations and replay."""

    def __init__(self, session):
        self.s = session
        require("panel" in session.data, "incomplete session configuration")
        check_accounting(session.data["panel"])
        self.cap = session.data["panel"]["cap"]

    def check_budget(self, count):
        d = self.s.data
        require(d["calls"] + count <= d["max_calls"] and
                d["reserved_tokens"] + self.cap * count <= d["max_tokens"],
                "budget exhausted")

    def _peers(self, key, payload):
        """Enumerate independent work from one frozen phase only."""
        d = self.s.data
        if payload["phase"].startswith("answer-"):
            for number, (sender, recipient, question) in d["rounds"][-1]["questions"].items():
                phase = f"answer-{number}"
                yield f"{len(d['rounds'])}:{phase}:{recipient}", dict(
                    payload, phase=phase, reviewer=recipient, sender=sender, question=question)
        else:
            # Reviewer identifiers can themselves contain colons.
            prefix = key[:-len(payload["reviewer"])]
            for who in d["reviewers"]:
                yield prefix + who, dict(payload, reviewer=who)

    def call(self, key, payload):
        d = self.s.data
        if key in d["tasks"]:
            return self._reserve(key, payload)
        check_accounting(d["panel"])
        width = d["panel"].get("parallelism", 1)
        require(not any(t["state"] == "pending" for t in d["tasks"].values()),
                "reconcile previous batch first")
        peers = []
        for name, item in self._peers(key, payload):
            if name not in d["tasks"]:
                peers.append((name, item))
                if len(peers) == width:
                    break
        require(peers and peers[0][0] == key, "phase ordering mismatch")
        self.check_budget(len(peers))
        batch = [self._reserve(name, item) for name, item in peers]
        self.s.save()
        raise Dispatch(batch[0] if width == 1 else {"batch": batch})

    def _reserve(self, key, payload):
        d = self.s.data
        tasks = d["tasks"]
        request = dict(payload, scope=d["panel"]["scopes"][payload["reviewer"]],
                       panel=d["reviewers"], reservation=self.cap,
                       isolation=d["panel"]["isolation"])
        if d["panel"]["accounting"] == "enforced":
            request["max_total_tokens"] = self.cap
        if "routing" in d["panel"]:
            stage = "blind" if payload["phase"] == "blind" else "review"
            request["selection"] = d["panel"]["routing"][stage]
        signature = digest(request)
        if key in tasks:
            task = tasks[key]
            require(task["digest"] == signature, "request changed")
            if task["state"] == "complete":
                return task["output"]
            raise Blocked("pending task: reconcile with host before continuing")
        require(d["calls"] < d["max_calls"] and
                d["reserved_tokens"] + self.cap <= d["max_tokens"], "budget exhausted")
        d["calls"] += 1
        d["reserved_tokens"] += self.cap
        tasks[key] = dict(state="pending", digest=signature, reservation=self.cap,
                          request=request, reviewer=payload["reviewer"], phase=payload["phase"])
        return dict(key=key, digest=signature, request=request)

    def submit(self, receipt):
        d = self.s.data
        task = d["tasks"].get(receipt["key"])
        require(task and task["state"] == "pending" and receipt["digest"] == task["digest"]
                and receipt["completed"] is True and receipt["reads_verified"] is True
                and text(receipt["task_id"]) and all(t.get("task_id") != receipt["task_id"]
                for t in d["tasks"].values()), "unverified or duplicate receipt")
        selection = task["request"].get("selection")
        if selection:
            require(receipt.get("requested") == selection and
                    receipt.get("model", selection["model"]) == selection["model"] and
                    receipt.get("effort", selection["effort"]) == selection["effort"],
                    "model or effort mismatch")
        used = receipt.get("tokens")
        require((used is None and d["panel"]["accounting"] == "reservation") or
                (type(used) is int and 0 <= used <= self.cap), "invalid token usage")
        phase, who, out = task["phase"], task["reviewer"], receipt["output"]
        if phase == "questions":
            require(isinstance(out, list) and len(out) <= 3 and all(
                isinstance(q, list) and len(q) == 2 and q[0] in d["reviewers"]
                and q[0] != who and text(q[1]) for q in out), "invalid questions")
        elif phase.startswith("answer-"):
            require(text(out), "empty answer")
        elif phase == "audit":
            findings(out["findings"], who)
            require(isinstance(out["closures"], dict), "missing closures")
            req = task["request"]
            for key, c in out["closures"].items():
                check_closure(key, c, req["critical"], who, req["revision"], self.s.path.parent)
        else:
            findings(out, who)
        task.pop("request")
        task.update(state="complete", task_id=receipt["task_id"], output=out,
                    tokens=used, requested=selection, effort=receipt.get("effort"),
                    model=receipt.get("model"), reads_verified=True)
        self.s.save()

    def final(self, candidate, directory, approval=None):
        d = self.s.data
        require(text(candidate) and d["rounds"] and
                all(r["phase"] == "synthesis" for r in d["rounds"]), "round incomplete")
        revision = digest(candidate)
        history = d.setdefault("audits", {})
        current = str(len(d["rounds"])) + "-" + revision
        record = history.setdefault(current, dict(candidate=candidate, reports={}))
        active = d.get("active_audit", current)
        require(active == current or (approval is None and
                active.split("-")[0] != current.split("-")[0]),
                "cannot approve a changed candidate")
        d["active_audit"] = current
        d.pop("decision", None)
        self.s.save()
        critical = {}
        def collect(items, author, source):
            for f in findings(items, author):
                if f["severity"] in ("Blocker", "critical"):
                    critical[digest([source, f])] = f

        for number, r in enumerate(d["rounds"]):
            for phase in ("reports", "revised"):
                for who, items in r[phase].items():
                    collect(items, who, [number, phase])
        for ref, previous in history.items():
            if ref != current:
                for who, result in previous["reports"].items():
                    collect(result["findings"], who, ref)
        base = digest(critical)
        for who in d["reviewers"]:
            out = self.call(f"{current}:{base}:audit:{who}", dict(
                phase="audit", reviewer=who, draft=candidate, critical=critical,
                revision=revision))
            record["reports"][who] = out
            self.s.save()
        unresolved = set(critical)
        proofs = {}
        for who, result in record["reports"].items():
            for key, c in result["closures"].items():
                check_closure(key, c, critical, who, revision, directory)
                unresolved.discard(key)
                proofs.setdefault(key, []).append([who, c])
        for who, result in record["reports"].items():
            for f in result["findings"]:
                if f["severity"] in ("Blocker", "critical"):
                    unresolved.add(digest([current, f]))
        token = digest([current, record["reports"], proofs])
        status = "BLOCKED" if unresolved else "AWAITING_HUMAN"
        if approval is not None:
            require(status == "AWAITING_HUMAN" and approval == token
                    and record.get("presented") == token, "approval mismatch")
            status = "APPROVED"
        if status == "AWAITING_HUMAN":
            record["presented"] = token
        d["decision"] = dict(status=status, open=sorted(unresolved), token=token)
        self.s.save()
        return d["decision"]


def create(path, config):
    panel = config["panel"]
    require(text(config["draft"]) and isinstance(panel["scopes"], dict)
            and config["max_rounds"] <= {3: 1, 5: 2, 8: 3, 12: 5}.get(len(panel["scopes"]), 0)
            and (panel["isolation"] == {"fork_turns": "none"} or
                 (panel["isolation"] == {"fork_context": False}
                  and panel["isolation"]["fork_context"] is False))
            and text(panel["probe_task"]) and panel["probe_passed"] is True
            and panel["accounting"] in ("reservation", "enforced")
            and type(panel["cap"]) is int and panel["cap"] > 0, "invalid preflight")
    check_accounting(panel)
    width = panel.get("parallelism", 1)
    require(type(width) is int and 1 <= width <= len(panel["scopes"]), "invalid parallelism")
    if "routing" in panel:
        routes = panel["routing"]
        catalog = panel.get("catalog")
        require(isinstance(routes, dict) and set(routes) == {"blind", "review"}
                and isinstance(catalog, dict), "missing model catalog or routing")
        for route in routes.values():
            require(isinstance(route, dict) and set(route) == {"model", "effort"}
                    and text(route["model"]) and text(route["effort"])
                    and isinstance(catalog.get(route["model"]), list)
                    and route["effort"] in catalog[route["model"]], "unsupported selection")
    for name, scope in panel["scopes"].items():
        require(text(name) and isinstance(scope, dict) and text(scope.get("persona"))
                and Path(scope["persona"]).is_absolute() and Path(scope["persona"]).is_file()
                and isinstance(scope.get("files"), list)
                and all(Path(p).is_absolute() and Path(p).is_file() for p in scope["files"]), "invalid scope")
    return Session(path, list(panel["scopes"]), config["draft"], config["max_calls"],
                   config["max_rounds"], config["max_tokens"], panel=panel)


def main(path, action, data):
    path = Path(path).resolve()
    require("openspec" not in path.parts, "use private scratch outside openspec")
    s = create(path, data) if action == "init" else Session.load(path)
    bridge = DirectEGM(s)
    if action == "pending":
        return [dict(key=k, digest=t["digest"], request=t["request"])
                for k, t in s.data["tasks"].items() if t["state"] == "pending"]
    if action == "submit":
        bridge.submit(data)
        return {"status": "recorded"}
    if action == "audit":
        return bridge.final(data["candidate"], path.parent, data.get("approval"))
    if action == "reopen":
        require(s.data.get("decision", {}).get("status") == "BLOCKED"
                and text(data["draft"]), "no critical reopening")
        bridge.check_budget(s.data["panel"].get("parallelism", 1))
        s.data.pop("decision")
        s.start_round(data["draft"])
    require(action in ("init", "next", "reopen"), "unknown action")
    r = bridge.run_round()
    return dict(status=r.phase, reports=r.reports, revised=r.revised,
                questions=r.questions, answers=r.answers)


if __name__ == "__main__":
    _, file, action = sys.argv
    try:
        result = main(file, action, {} if action in ("next", "pending") else json.load(sys.stdin))
    except Dispatch as pause:
        result = pause.args[0]
    print(json.dumps(result, ensure_ascii=False))
