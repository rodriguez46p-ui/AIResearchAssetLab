# Production workflow

Discipline notes for anyone modifying or extending the pack. The goal is
that a teammate can pick this up and stay on-brand without me in the room.

## Naming conventions

- **Files**: lowercase + underscores, no version suffixes
  (`ai_core.obj`, not `AICore_v2.obj`).
- **Manifest IDs**: namespaced by category — `icon_*`, `tex_*`, `model_*`,
  `render_*`. Shared slugs across categories are explicitly allowed
  (e.g. `tex_wall_panel` and `model_wall_panel`) and the namespace prevents
  collisions in the manifest.
- **Inside an OBJ**: one `o <name>` per file. No "Object.001" cruft.
- **Animation tags**: lowercase, one word — `idle`, `scan`, `move`, `alert`.

## Scale conventions

- **3D**: 1 unit = 1 m. Walls are 2.0 m wide × 2.5 m tall. Floor tiles are
  2.0 m × 2.0 m. The drone is ~0.5 m across so it reads as a small helper.
- **Pixel**: 64 × 64 sprite, ~80 % silhouette fill, anchor near the bottom
  third of the cell so engine-side scaling rotates around something sensible.
- **Icons**: 64 × 64 viewport with a 6-px safe margin. Strokes are 3 px
  primary / 2 px accent — never thinner, otherwise icons lose body at the
  small sizes UI actually shows.

## Palette

| Token | Hex | Use |
|---|---|---|
| `bg_void` | `#06080f` | scene background |
| `bg_deep` | `#0d1426` | major surface |
| `bg_panel` | `#162038` | hull dark / cards |
| `bg_panel_lit` | `#23304c` | hull light / hover state |
| `surface` | `#cdd7e6` | foreground text on dark |
| `surface_dim` | `#8893aa` | secondary text |
| `ink` | `#070b16` | hard shadow / cavity |
| `accent_cyan` | `#54e3ff` | primary accent / data / emissive |
| `accent_cyan_dim` | `#2992b8` | rim / trim |
| `accent_amber` | `#f4b942` | utility / power / warning |
| `accent_amber_dim` | `#a67a1f` | secondary amber fill |
| `hazard_magenta` | `#ff4da6` | hazards only — never on body parts |
| `status_green` | `#6ee7b7` | nominal status |
| `data_violet` | `#a78bfa` | reserved for future hologram |

Anything outside this token table is a smell — open `src/palette.py` and
add it there first.

## Export settings

- **SVG**: 64 × 64 viewBox, `fill="none"` defaults, `stroke-linecap="round"`,
  `stroke-linejoin="round"`. No raster fallbacks embedded.
- **PNG (pixel art)**: PNG-8 or PNG-32 with hard alpha, no premultiplied
  alpha, nearest-neighbor scaling expected downstream.
- **PNG (textures)**: PNG-24, sRGB. Tileable on both axes — verify by tiling
  in the viewer or running `Image.tile()` in PIL.
- **OBJ**: vertex positions + vertex normals + `usemtl`. No UVs yet (see
  limitations). One object per file. `mtllib habitat.mtl` references the
  shared material library.
- **JSON sprite metadata**: Aseprite schema, `format: "RGBA8888"`, durations
  in ms. Tags use `direction: "forward"` — pingpong tags are explicit when
  introduced.

## QA checklist

Before shipping a change to any asset:

- [ ] `python src/generate_assets.py` runs to completion with no warnings.
- [ ] `python src/validate_manifest.py` reports **passed == total**.
- [ ] The icon contact sheet (`assets/vector/icon_contact_sheet.png`)
      shows the new icon in the right family color/weight.
- [ ] The texture contact sheet shows tileable seams (drag-tile in the
      browser viewer or visually confirm in GIMP / Krita).
- [ ] Any modified model imports into Blender / a glTF viewer with the
      correct object name and material assignments.
- [ ] If the change touched the pixel sheet, the demo viewer loops cleanly
      under each tag.
- [ ] If the change touched the palette, every contact sheet was
      regenerated (`python src/build_contact_sheets.py`) — manual checks of
      one icon are not enough.

## Handoff to a downstream team

A production team gets:

1. **The manifest** (`manifest/asset_manifest.json`) as the index — they
   read it, never crawl directories.
2. **Repo-relative paths** in the manifest so a CDN/CI step can prefix a
   base URL trivially.
3. **Per-asset metadata**: `intended_use` is one sentence; `source_tool`
   describes how it was authored; `tags` are queryable; `dimensions` /
   `vertex_count` / `triangle_count` let an engine budget memory.
4. **Reproducibility**: re-running the pipeline yields byte-identical
   output. A downstream pipeline can hash the manifest as a version key.
5. **Attribution**: `manifest/attribution.json` even though the pack is
   100 % original — so it's already in the right shape if a third-party
   asset joins later.

## Adding a new asset

1. Pick the right generator under `src/generators/`.
2. Add a builder function; reuse helpers (`add_box`, `add_cylinder`,
   `_filled_rect`, `_tileable_value_noise`).
3. Add an entry to the generator's `builders` / `ICONS` / `FRAMES` list.
4. Run `python src/generate_assets.py`.
5. Run `python src/validate_manifest.py`.
6. Open the demo viewer and confirm the asset appears under the right tab.
7. If it's a new category, also update the README's "what's in the pack"
   table and the workflow palette block above.
