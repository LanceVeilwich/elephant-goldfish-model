"""Local, versioned JSON checkpoints. Single writer; trusted local storage."""
import json
import os
import tempfile
from pathlib import Path
from .engine import Round

def save_round(path, round_):
    path = Path(path)
    data = {"version": 1, "reviewers": list(round_.reviewers),
            "reports": round_.reports, "revised": round_.revised,
            "questions": round_.questions, "answers": round_.answers,
            "phase": round_.phase}
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False)
    # Validate before replacing an existing checkpoint.
    restore(json.loads(payload))
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".parlamento-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def restore(data):
    if data["version"] != 1:
        raise ValueError("unsupported checkpoint version")
    r = Round(tuple(data["reviewers"]))
    phase = data["phase"]
    if phase not in ("blind", "reconsider", "debate", "synthesis"):
        raise ValueError("invalid phase")
    for reviewer, findings in data["reports"].items():
        r.report(reviewer, findings)
    if phase != "blind":
        r.exchange()
        for reviewer, findings in data["revised"].items():
            r.revise(reviewer, findings)
    elif data["revised"]:
        raise ValueError("premature revisions")
    if phase in ("debate", "synthesis"):
        r.debate()
        for key, question in sorted(data["questions"].items(), key=lambda item: int(item[0])):
            if str(r.ask(*question)) != key:
                raise ValueError("invalid question sequence")
        for key, answer in data["answers"].items():
            r.answer(int(key), r.questions[int(key)][1], answer)
    elif data["questions"] or data["answers"]:
        raise ValueError("premature debate")
    if phase == "synthesis":
        r.seal()
    return r

def load_round(path):
    with Path(path).open(encoding="utf-8") as stream:
        return restore(json.load(stream))
