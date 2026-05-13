"""Rebuild only the software-rendered 3D previews.

Useful when iterating on camera framing / shading without touching the
upstream OBJ files. Reads everything in assets/models/*.obj and writes
assets/renders/render_<id>.png.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.generators import renderer  # noqa: E402


def main() -> int:
    models_dir = ROOT / "assets" / "models"
    out_dir = ROOT / "assets" / "renders"
    if not models_dir.exists():
        print(f"No models directory at {models_dir}; run generate_assets.py first.")
        return 1
    entries = renderer.render_all_models(models_dir, out_dir)
    print(f"Rendered {len(entries)} previews to {out_dir}")
    for e in entries:
        print(f"  - {e['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
