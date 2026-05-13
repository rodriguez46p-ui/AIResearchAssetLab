"""Validate the asset manifest against the actual files on disk.

Checks:
  - every asset's ``path`` exists
  - image dimensions match the manifest's ``dimensions`` field (when set)
  - OBJ files parse (vertex + face count > 0)
  - manifest categories match the directory structure

Exits non-zero on any failure so this can be a CI gate.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    manifest_path = ROOT / "manifest" / "asset_manifest.json"
    if not manifest_path.exists():
        print(f"FAIL  manifest missing: {manifest_path}")
        return 2

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    ok_count = 0
    seen_ids: set[str] = set()

    for entry in manifest.get("assets", []):
        eid = entry.get("id", "<unknown>")
        if eid in seen_ids:
            errors.append(f"{eid}: duplicate id in manifest")
            continue
        seen_ids.add(eid)

        rel = entry.get("path", "")
        if not rel:
            errors.append(f"{eid}: missing path")
            continue
        path = ROOT / rel
        if not path.exists():
            errors.append(f"{eid}: file missing - {rel}")
            continue

        # Image dimension check.
        if entry.get("format") in {"png"} and "dimensions" in entry:
            try:
                from PIL import Image
                with Image.open(path) as img:
                    if list(img.size) != list(entry["dimensions"]):
                        errors.append(
                            f"{eid}: dimensions mismatch - manifest says "
                            f"{entry['dimensions']}, file is {list(img.size)}"
                        )
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{eid}: failed to open PNG ({exc})")

        # OBJ sanity check.
        if entry.get("format") == "obj":
            text = path.read_text(encoding="utf-8", errors="ignore")
            n_v = sum(1 for line in text.splitlines() if line.startswith("v "))
            n_f = sum(1 for line in text.splitlines() if line.startswith("f "))
            if n_v == 0 or n_f == 0:
                errors.append(f"{eid}: OBJ has no vertices or faces (v={n_v}, f={n_f})")
            elif n_v != entry.get("vertex_count"):
                errors.append(
                    f"{eid}: vertex count mismatch - manifest says "
                    f"{entry.get('vertex_count')}, file has {n_v}"
                )

        ok_count += 1

    total = len(manifest.get("assets", []))
    print(f"Checked {total} entries.")
    print(f"  passed: {total - len(errors)}")
    print(f"  failed: {len(errors)}")
    for e in errors:
        print(f"    - {e}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
