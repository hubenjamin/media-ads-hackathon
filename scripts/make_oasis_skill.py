"""Regenerate oasis/skills/engine-bundle.md from web/bundle.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mediamix.oasis_skill import render_engine_bundle  # noqa: E402

if __name__ == "__main__":
    out = ROOT / "oasis" / "skills" / "engine-bundle.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_engine_bundle(json.loads((ROOT / "web" / "bundle.json").read_text())))
    print(f"wrote {out}")
