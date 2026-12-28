"""Build the Parlamento Alpha distribution without changing EGM manifests."""
import json
from pathlib import Path
import sys
import tempfile

import pack_plugin


def build(root, output):
    repo = "https://github.com/LanceVeilwich/elephant-goldfish-model"
    with tempfile.TemporaryDirectory() as tmp:
        stage, _ = pack_plugin.build(root, "openai", Path(tmp))
        for name in ("plugin.json", ".codex-plugin/plugin.json"):
            path = stage / name
            meta = json.loads(path.read_text(encoding="utf-8"))
            meta.update(name="parlamento", version="2.0.0-alpha.2",
                        author={"name": "LanceVeilwich"}, homepage=repo,
                        repository=repo, description="Deliberación y auditoría de planes con EGM.")
            if name == "plugin.json":
                meta["displayName"] = "Parlamento"
                interface = meta["extensions"]["com.openai"]["interface"]
            else:
                interface = meta["interface"]
            for field in list(interface):
                if field.endswith("URL"):
                    del interface[field]
            interface.update(displayName="Parlamento", developerName="LanceVeilwich",
                             shortDescription="Revisión de planes con agentes",
                             longDescription="Adaptación de Elephant-Goldfish Model de Google. "
                             "Requiere Python, archivos y agentes con contexto fresco.",
                             defaultPrompt=["Usa Parlamento para revisar este plan."])
            path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        sources = {p.relative_to(stage): p for p in stage.rglob("*") if p.is_file()}
        for name in ("engine.py", "orchestrator.py", "storage.py", "provider.py",
                     "audit.py", "native.py", "README.md"):
            key = Path("parlamento") / name
            src = root / key
            if src.is_symlink() or not src.resolve().is_relative_to(root):
                raise ValueError(key)
            sources[key] = src
        if Path("skills/parlamento/SKILL.md") not in sources:
            raise ValueError("Missing Parlamento skill")
        market = Path(".agents/plugins/marketplace.json")
        config = json.loads((root / market).read_text(encoding="utf-8"))
        config["name"] = config["plugins"][0]["name"] = "parlamento"
        config["interface"]["displayName"] = "Parlamento"
        sources[market] = Path(tmp) / "marketplace.json"
        sources[market].write_text(json.dumps(config, indent=2), encoding="utf-8")
        pack_plugin._write(sources, output / "parlamento", output / "parlamento.zip")


if __name__ == "__main__":
    build(Path(__file__).resolve().parents[1], Path(sys.argv[1]).resolve())
