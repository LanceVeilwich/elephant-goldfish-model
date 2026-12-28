"""Parlamento: deterministic deliberation ledger, not a native agent launcher."""
from dataclasses import dataclass, field

@dataclass
class Round:
    reviewers: tuple
    reports: dict = field(default_factory=dict)
    revised: dict = field(default_factory=dict)
    questions: dict = field(default_factory=dict)
    answers: dict = field(default_factory=dict)
    phase: str = "blind"

    def __post_init__(self):
        if len(self.reviewers) not in (3, 5, 8, 12) or len(set(self.reviewers)) != len(self.reviewers):
            raise ValueError("invalid panel")

    def report(self, reviewer, findings):
        if self.phase != "blind" or reviewer not in self.reviewers or reviewer in self.reports:
            raise ValueError("invalid report")
        self.reports[reviewer] = tuple(findings)

    def exchange(self):
        if self.phase != "blind" or set(self.reports) != set(self.reviewers):
            raise ValueError("incomplete blind round")
        self.phase = "reconsider"
        return dict(self.reports)

    def revise(self, reviewer, findings):
        if self.phase != "reconsider" or reviewer not in self.reviewers or reviewer in self.revised:
            raise ValueError("invalid revision")
        self.revised[reviewer] = tuple(findings)

    def debate(self):
        if self.phase != "reconsider" or set(self.revised) != set(self.reviewers):
            raise ValueError("incomplete revisions")
        self.phase = "debate"
        return dict(self.revised)

    def ask(self, sender, recipient, question):
        if self.phase != "debate" or sender not in self.reviewers or recipient not in self.reviewers or sender == recipient:
            raise ValueError("invalid question")
        if sum(q[0] == sender for q in self.questions.values()) >= 3 or not question.strip():
            raise ValueError("question limit or empty question")
        key = len(self.questions) + 1
        self.questions[key] = (sender, recipient, question)
        return key

    def answer(self, key, reviewer, response):
        if self.phase != "debate" or key not in self.questions or self.questions[key][1] != reviewer or key in self.answers or not response.strip():
            raise ValueError("invalid answer")
        self.answers[key] = response

    def seal(self):
        if self.phase != "debate" or self.questions.keys() != self.answers.keys():
            raise ValueError("unanswered questions")
        self.phase = "synthesis"

def approval_gate(findings, audit_complete, human_approved):
    """Input findings must include all original, revised and audit blockers."""
    if not audit_complete:
        return "BLOCKED"
    for finding in findings:
        if finding["severity"] in ("Blocker", "critical"):
            if finding.get("status") not in ("verified_fixed", "verified_refuted") or not finding.get("closure_evidence"):
                return "BLOCKED"
    return "APPROVED" if human_approved else "AWAITING_HUMAN"
