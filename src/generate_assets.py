"""Top-level pipeline driver.

Regenerates the entire asset pack end-to-end in dependency order:

  1. SVG icons + contact sheet
  2. Pixel-art drone sprite sheet
  3. Tileable textures + contact sheet
  4. Procedural 3D models (.obj + .mtl)
  5. Software-rendered 3D previews
  6. Hero concept board (depends on every other step)
  7. asset_manifest.json (aggregates every step's entries)

The pipeline is intentionally synchronous and deterministic: re-running it
produces byte-identical output assuming the random seeds in the generators
don't change. That's the property a portfolio reviewer should be able to
verify with one command.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

# Make the package importable when run as a script.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.generators import icons, pixel, textures, models, renderer, concept   # noqa: E402
from src.palette import PROJECT_NAME, THEME_NAME, SHORT_DESCRIPTION             # noqa: E402


def _stamp(start: float, label: str) -> None:
    elapsed = time.perf_counter() - start
    print(f"  [{elapsed:5.2f}s] {label}", flush=True)


def run_pipeline(out_root: Path, *, skip_renders: bool = False) -> dict:
    out_root.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    entries: list[dict] = []

    print(f"== {PROJECT_NAME} ==")
    print(f"   theme : {THEME_NAME}")
    print(f"   root  : {out_root}\n")

    print("[1/6] Icons...", flush=True)
    entries += icons.main(out_root)
    _stamp(start, f"icons OK ({len([e for e in entries if e['category']=='vector'])} entries)")

    print("[2/6] Pixel art...", flush=True)
    entries += pixel.main(out_root)
    _stamp(start, "pixel OK")

    print("[3/6] Textures...", flush=True)
    entries += textures.main(out_root)
    _stamp(start, "textures OK")

    print("[4/6] Models...", flush=True)
    entries += models.main(out_root)
    _stamp(start, "models OK")

    if not skip_renders:
        print("[5/6] Software-rendered model previews...", flush=True)
        renders_dir = out_root / "assets" / "renders"
        render_entries = renderer.render_all_models(out_root / "assets" / "models", renders_dir)
        entries += render_entries
        _stamp(start, f"renders OK ({len(render_entries)} previews)")
    else:
        print("[5/6] Skipping renders (--skip-renders).")

    print("[6/6] Concept board...", flush=True)
    entries += concept.main(out_root)
    _stamp(start, "concept board OK")

    manifest = _write_manifest(out_root, entries)
    _write_attribution(out_root)
    _stamp(start, "manifest + attribution written")

    print(f"\nDone. {len(entries)} asset entries, manifest at {manifest.as_posix()}")
    return {"entries": len(entries), "manifest": str(manifest)}


def _write_manifest(out_root: Path, entries: list[dict]) -> Path:
    manifest_dir = out_root / "manifest"
    manifest_dir.mkdir(parents=True, exist_ok=True)

    # Generators built absolute POSIX paths because they don't know where the
    # repo root is. Rewrite to repo-relative paths here so the manifest is
    # portable between checkouts and the validator's existence check uses
    # ROOT-anchored paths.
    root_posix = out_root.as_posix().rstrip("/") + "/"
    for entry in entries:
        for key in ("path", "metadata_path", "material_library", "source_model"):
            value = entry.get(key)
            if isinstance(value, str) and value.startswith(root_posix):
                entry[key] = value[len(root_posix):]

    payload = {
        "project": PROJECT_NAME,
        "theme": THEME_NAME,
        "description": SHORT_DESCRIPTION,
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "asset_count": len(entries),
        "categories": sorted({e["category"] for e in entries}),
        "assets": entries,
    }
    path = manifest_dir / "asset_manifest.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def _write_attribution(out_root: Path) -> Path:
    payload = {
        "project": PROJECT_NAME,
        "license": "MIT",
        "third_party": [],
        "note": (
            "All assets in this pack are original and were procedurally authored by "
            "scripts in src/. No third-party art, fonts, or models are included."
        ),
    }
    path = out_root / "manifest" / "attribution.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="Regenerate the AI Research Asset Lab pack.")
    parser.add_argument("--out", default=str(ROOT), help="Repository root (defaults to script root)")
    parser.add_argument("--skip-renders", action="store_true",
                        help="Skip the slow software-renderer step (textures/icons still generated)")
    args = parser.parse_args()
    run_pipeline(Path(args.out), skip_renders=args.skip_renders)
    return 0


if __name__ == "__main__":
    sys.exit(main())
