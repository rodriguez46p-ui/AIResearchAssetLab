# Asset viewer (demo)

This is the browser-based "Godot-style" demo for the AI Research Asset Lab.
Why a browser viewer rather than a Godot project: Godot is not available in
the build environment used to generate this portfolio sample, but the demo
still needs to actually *show* the assets - so the viewer is built on
Three.js, loads the real generated `.obj` files, and is one Godot-import
step away from being a Godot scene.

The viewer has four tabs:

- **3D Props** - Three.js scene that loads the real OBJ + MTL files from
  `assets/models/`, lets you orbit the camera, and swap between the six
  modular props. The materials are re-mapped to the project palette at
  runtime so the viewer matches the rest of the pack visually.
- **Icons** - lazy-loaded SVG grid pulling every icon under
  `assets/vector/icons/`.
- **Sprite** - plays the drone sprite sheet using the Aseprite-compatible
  JSON tags. Buttons let you switch between `idle`, `scan`, `move`, `alert`.
- **Textures** - tileable-texture gallery with channel + dimension callouts.

## Running locally

The demo reads `manifest/asset_manifest.json` and the asset files relative
to the repo root, so it needs to be served over HTTP (not opened via
`file://`). The simplest way:

```bash
# From the repository root, not from this folder:
python -m http.server 8000
```

Then open <http://localhost:8000/assets/demo/index.html>.

## Offline fallback

If the Three.js CDN can't be reached, the viewer shows a clear in-page
message and the 2D tabs still work because they don't depend on Three.js.
For a full offline build, download `three.min.js`, `OBJLoader.js`,
`MTLLoader.js`, and `OrbitControls.js` into `./vendor/` and update the
script tags in `index.html`.
