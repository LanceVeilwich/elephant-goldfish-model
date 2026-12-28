"""Fail-closed audit of a supplied finding ledger; not proof of host identity."""
def audit_gate(original, revised, audit, closures, human_approved=False):
    findings = {}
    for group in (original, revised, audit):
        if not isinstance(group, list):
            return "BLOCKED"
        for f in group:
            if not isinstance(f, dict) or not f.get("id") or not f.get("reviewer") or f.get("severity") not in ("Blocker","critical","Major","Nit","high","medium","low"):
                return "BLOCKED"
            if f["severity"] in ("Blocker","critical"):
                findings.setdefault(f["id"], set()).add(f["reviewer"])
    for key, authors in findings.items():
        c = closures.get(key, {})
        if (c.get("status") not in ("verified_fixed","verified_refuted")
            or not c.get("reviewer") or c["reviewer"] in authors
            or not c.get("evidence") or c.get("test_result") != "PASS"):
            return "BLOCKED"
    return "AWAITING_HUMAN" if human_approved is not True else "APPROVED"
