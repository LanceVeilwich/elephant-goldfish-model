"""Native host bridge. Callbacks must be supplied by the actual EGM harness."""
from .orchestrator import Blocked

class NativeEGM:
    def __init__(self, spawn, wait, schema, probe, scopes):
        if "fork_context" in schema:
            self.isolation = {"fork_context": False}
        elif "fork_turns" in schema:
            self.isolation = {"fork_turns": "none"}
        else:
            raise Blocked("no fresh-context parameter")
        if probe(self.isolation) is not True:
            raise Blocked("fresh-context probe failed")
        self.spawn, self.wait, self.scopes = spawn, wait, scopes
        self.fresh_context_verified = True

    def run(self, payload, max_tokens):
        reviewer = payload["reviewer"]
        if reviewer not in self.scopes:
            raise Blocked("reviewer scope missing")
        task = self.spawn(payload=payload, scope=self.scopes[reviewer],
                          max_tokens=max_tokens, **self.isolation)
        if not task:
            raise Blocked("no native task identifier")
        result = self.wait(task)
        if result.get("task_id") != task or result.get("completed") is not True:
            raise Blocked("native completion not verified")
        return result
