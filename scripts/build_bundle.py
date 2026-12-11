"""Write web/bundle.json (run from repo root: .venv/bin/python scripts/build_bundle.py)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mediamix.export import build_bundle  # noqa: E402

if __name__ == "__main__":
    out = ROOT / "web" / "bundle.json"
    out.write_text(json.dumps(build_bundle(), indent=1))
    print(f"wrote {out}")
