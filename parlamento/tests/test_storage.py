import json
import tempfile
import unittest
from pathlib import Path
from parlamento.engine import Round
from parlamento.storage import save_round, load_round

class StorageTests(unittest.TestCase):
    def test_resume_each_phase(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "round.json"
            r = Round(("a", "b", "c"))
            r.report("a", [{"id": "a-1"}])
            save_round(path, r)
            r = load_round(path)
            self.assertEqual(r.reports["a"], ({"id": "a-1"},))
            for reviewer in ("b", "c"):
                r.report(reviewer, [])
            r.exchange()
            r.revise("a", [])
            save_round(path, r)
            r = load_round(path)
            for reviewer in ("b", "c"):
                r.revise(reviewer, [])
            r.debate()
            key = r.ask("a", "b", "why?")
            save_round(path, r)
            r = load_round(path)
            with self.assertRaises(ValueError):
                r.seal()
            r.answer(key, "b", "evidence")
            r.seal()
            save_round(path, r)
            self.assertEqual(load_round(path), r)

    def test_invalid_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "round.json"
            save_round(path, Round(("a", "b", "c")))
            data = json.loads(path.read_text())
            data["phase"] = "synthesis"
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                load_round(path)

    def test_invalid_save_preserves_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "round.json"
            r = Round(("a", "b", "c"))
            save_round(path, r)
            r.phase = "synthesis"
            with self.assertRaises(ValueError):
                save_round(path, r)
            self.assertEqual(load_round(path).phase, "blind")
