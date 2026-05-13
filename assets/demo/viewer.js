/* AI Research Asset Lab - viewer
 *
 * Reads ../../manifest/asset_manifest.json, then:
 *  - 3D tab: loads each .obj + habitat.mtl via Three.js OBJLoader/MTLLoader,
 *            puts them into a shared scene, swaps between them on click,
 *            optional auto-orbit camera.
 *  - Icons tab: lazy-loads each SVG and pins it into a grid.
 *  - Pixel tab: plays the drone sprite sheet using the Aseprite JSON tags.
 *  - Textures tab: shows each tileable texture at native scale.
 *
 * No build step. Three.js is loaded from a CDN; if it fails (offline) we
 * show a clear fallback message and still render the 2D tabs.
 */

(() => {
  const ROOT = "..";          // assets/demo/.. -> assets
  const REPO_ROOT = "../..";  // manifest/asset_manifest.json lives here

  const tabs = document.querySelectorAll(".tab");
  const panels = document.querySelectorAll("main .panel");
  tabs.forEach(tab => tab.addEventListener("click", () => {
    tabs.forEach(t => t.classList.toggle("is-active", t === tab));
    const name = tab.dataset.tab;
    panels.forEach(p => p.classList.toggle("hidden", p.id !== `tab-${name}`));
  }));

  fetch(`${REPO_ROOT}/manifest/asset_manifest.json`)
    .then(r => r.json())
    .then(initialize)
    .catch(err => {
      console.error("Could not load manifest", err);
      document.querySelector("#three-fallback").hidden = false;
    });

  function initialize(manifest) {
    const byCategory = (cat) =>
      manifest.assets.filter(a => a.category === cat);

    initThreeViewer(byCategory("model").filter(a => a.format === "obj"));
    initIconGrid(byCategory("vector").filter(a => a.format === "svg"));
    initPixelTab(byCategory("pixel"));
    initTextureGrid(byCategory("texture").filter(a => !a.id.endsWith("contact_sheet")));
  }

  // -------------------------------------------------------------------
  // 3D tab
  // -------------------------------------------------------------------

  function initThreeViewer(models) {
    if (typeof THREE === "undefined") {
      document.querySelector("#three-fallback").hidden = false;
      return;
    }

    const canvas = document.getElementById("three-canvas");
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    renderer.setPixelRatio(window.devicePixelRatio || 1);
    renderer.setClearColor(0x0d1426, 1);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
    camera.position.set(3.5, 2.4, 4.2);

    const controls = new THREE.OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.target.set(0, 0.6, 0);

    // Lighting - rim cyan + warm key + soft fill, matches the palette.
    scene.add(new THREE.AmbientLight(0x18223a, 1.0));
    const key = new THREE.DirectionalLight(0xffe0a6, 1.2);
    key.position.set(4, 6, 4);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0x54e3ff, 0.85);
    rim.position.set(-4, 3, -3);
    scene.add(rim);

    // Ground hint - a faint grid so scale is readable.
    const grid = new THREE.GridHelper(20, 20, 0x23304c, 0x162038);
    grid.position.y = 0.001;
    scene.add(grid);

    // Empty group that we swap models into.
    const propGroup = new THREE.Group();
    scene.add(propGroup);

    const list = document.getElementById("model-list");
    const yaw = document.getElementById("yaw");
    const pitch = document.getElementById("pitch");
    const auto = document.getElementById("auto-rotate");

    function applyCameraSliders() {
      const y = (parseInt(yaw.value, 10) * Math.PI) / 180;
      const p = (parseInt(pitch.value, 10) * Math.PI) / 180;
      const r = camera.position.length();
      camera.position.set(
        r * Math.cos(p) * Math.sin(y),
        r * Math.sin(p) + 0.6,
        r * Math.cos(p) * Math.cos(y)
      );
      controls.update();
    }
    yaw.addEventListener("input", () => { auto.checked = false; applyCameraSliders(); });
    pitch.addEventListener("input", () => { auto.checked = false; applyCameraSliders(); });

    let currentModelId = null;
    const objCache = new Map();

    models.forEach(model => {
      const li = document.createElement("li");
      li.textContent = model.name;
      li.dataset.id = model.id;
      li.addEventListener("click", () => loadModel(model));
      list.appendChild(li);
    });

    function loadModel(model) {
      if (model.id === currentModelId) return;
      currentModelId = model.id;

      document.querySelectorAll("#model-list li").forEach(li =>
        li.classList.toggle("is-active", li.dataset.id === model.id)
      );
      document.getElementById("meta-name").textContent = model.name;
      document.getElementById("meta-stats").textContent =
        `${model.vertex_count.toLocaleString()} verts - ${model.triangle_count.toLocaleString()} tris - ${model.format.toUpperCase()}`;
      document.getElementById("meta-use").textContent = model.intended_use || "";

      // Clear group
      while (propGroup.children.length) propGroup.remove(propGroup.children[0]);

      const objPath = `${REPO_ROOT}/${model.path}`;
      const mtlPath = model.material_library ? `${REPO_ROOT}/${model.material_library}` : null;

      const placeAndShow = (obj) => {
        // Re-color via material name -> palette, since OBJLoader doesn't always
        // resolve the .mtl in headless contexts.
        obj.traverse(child => {
          if (child.isMesh) {
            const matName = (child.material && child.material.name) || "default";
            child.material = materialFor(matName, child.material);
            child.castShadow = true;
            child.receiveShadow = true;
          }
        });
        // Center on origin and normalize size to ~2.5 units.
        const box = new THREE.Box3().setFromObject(obj);
        const center = box.getCenter(new THREE.Vector3());
        obj.position.sub(center);
        const size = box.getSize(new THREE.Vector3()).length();
        const targetSize = 3.0;
        if (size > 0) obj.scale.setScalar(targetSize / size);
        propGroup.add(obj);
      };

      if (objCache.has(model.id)) {
        placeAndShow(objCache.get(model.id).clone(true));
        return;
      }

      const objLoader = new THREE.OBJLoader();
      const fetchObj = () => objLoader.load(objPath, obj => {
        objCache.set(model.id, obj.clone(true));
        placeAndShow(obj);
      });

      if (mtlPath && typeof THREE.MTLLoader !== "undefined") {
        const mtlLoader = new THREE.MTLLoader();
        mtlLoader.load(mtlPath, mtl => {
          mtl.preload();
          objLoader.setMaterials(mtl);
          fetchObj();
        }, undefined, fetchObj);
      } else {
        fetchObj();
      }
    }

    // Resize handling.
    function resize() {
      const w = canvas.clientWidth;
      const h = canvas.clientHeight;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }
    new ResizeObserver(resize).observe(canvas);
    resize();

    // Animation loop.
    const clock = new THREE.Clock();
    function animate() {
      requestAnimationFrame(animate);
      const dt = clock.getDelta();
      if (auto.checked) {
        const r = camera.position.length();
        const angle = Math.atan2(camera.position.x, camera.position.z) + dt * 0.4;
        const y = camera.position.y;
        camera.position.set(Math.sin(angle) * Math.sqrt(r * r - y * y),
                            y,
                            Math.cos(angle) * Math.sqrt(r * r - y * y));
        camera.lookAt(controls.target);
      }
      controls.update();
      renderer.render(scene, camera);
    }
    animate();

    // Auto-load the first model.
    if (models.length) loadModel(models.find(m => m.id === "ai_core") || models[0]);
  }

  // Map MTL material name -> a real Three.js material that matches the palette.
  function materialFor(name, existing) {
    const palette = {
      hull_dark:      { color: 0x162038, emissive: 0x000000, roughness: 0.6 },
      hull_light:     { color: 0x23304c, emissive: 0x000000, roughness: 0.55 },
      trim_cyan:      { color: 0x2992b8, emissive: 0x102036, roughness: 0.4 },
      emissive_cyan:  { color: 0x54e3ff, emissive: 0x54e3ff, emissiveIntensity: 0.9, roughness: 0.3 },
      trim_amber:     { color: 0xf4b942, emissive: 0x4a3010, emissiveIntensity: 0.4, roughness: 0.4 },
      hazard:         { color: 0xff4da6, emissive: 0x3a0a23, roughness: 0.4 },
      surface:        { color: 0xcdd7e6, roughness: 0.5 },
      ink:            { color: 0x070b16, roughness: 0.4 },
      default:        { color: 0x4a587a, roughness: 0.6 },
    };
    const spec = palette[name] || palette.default;
    return new THREE.MeshStandardMaterial(spec);
  }

  // -------------------------------------------------------------------
  // Icons tab
  // -------------------------------------------------------------------

  function initIconGrid(icons) {
    const grid = document.getElementById("icon-grid");
    icons.forEach(icon => {
      const cell = document.createElement("div");
      cell.className = "cell";
      const img = document.createElement("img");
      img.src = `${REPO_ROOT}/${icon.path}`;
      img.alt = icon.name;
      img.width = 96;
      img.height = 96;
      cell.appendChild(img);
      const name = document.createElement("div");
      name.className = "name";
      name.textContent = icon.name;
      cell.appendChild(name);
      const tag = document.createElement("div");
      tag.className = "meta";
      tag.textContent = (icon.tags || []).join(" - ") || "vector";
      cell.appendChild(tag);
      grid.appendChild(cell);
    });
  }

  // -------------------------------------------------------------------
  // Pixel tab
  // -------------------------------------------------------------------

  function initPixelTab(pixelAssets) {
    const sheetMeta = pixelAssets.find(a => a.id === "drone_spritesheet");
    if (!sheetMeta) return;

    const canvas = document.getElementById("pixel-canvas");
    const ctx = canvas.getContext("2d");
    ctx.imageSmoothingEnabled = false;
    canvas.width = sheetMeta.frame_size[0] * 4;
    canvas.height = sheetMeta.frame_size[1] * 4;

    const img = new Image();
    img.src = `${REPO_ROOT}/${sheetMeta.path}`;

    let metadata = null;
    fetch(`${REPO_ROOT}/${sheetMeta.metadata_path}`)
      .then(r => r.json())
      .then(d => { metadata = d; });

    let activeTag = "idle";
    let frameIndex = 0;
    let lastSwap = performance.now();

    document.querySelectorAll(".tag").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tag").forEach(b => b.classList.toggle("is-active", b === btn));
        activeTag = btn.dataset.tag;
        frameIndex = 0;
      });
    });

    function draw() {
      if (metadata && img.complete) {
        const tag = metadata.meta.frameTags.find(t => t.name === activeTag);
        if (tag) {
          const inTag = frameIndex - tag.from;
          const total = tag.to - tag.from + 1;
          const idx = tag.from + Math.abs(inTag % total);
          const frameName = Object.keys(metadata.frames)[idx];
          const frame = metadata.frames[frameName];
          if (frame) {
            ctx.fillStyle = "#0d1426";
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            ctx.drawImage(
              img,
              frame.frame.x, frame.frame.y, frame.frame.w, frame.frame.h,
              0, 0, canvas.width, canvas.height
            );
            const now = performance.now();
            if (now - lastSwap > (frame.duration || 150)) {
              frameIndex++;
              lastSwap = now;
            }
          }
        }
      }
      requestAnimationFrame(draw);
    }
    draw();
  }

  // -------------------------------------------------------------------
  // Textures tab
  // -------------------------------------------------------------------

  function initTextureGrid(textures) {
    const grid = document.getElementById("texture-grid");
    textures.forEach(tex => {
      const cell = document.createElement("div");
      cell.className = "cell";
      const img = document.createElement("img");
      img.src = `${REPO_ROOT}/${tex.path}`;
      img.alt = tex.name;
      img.style.imageRendering = "pixelated";
      img.style.maxHeight = "240px";
      cell.appendChild(img);
      const name = document.createElement("div");
      name.className = "name";
      name.textContent = tex.name;
      cell.appendChild(name);
      const meta = document.createElement("div");
      meta.className = "meta";
      meta.textContent = `${tex.channel || "diffuse"} - ${tex.dimensions.join("x")} - tileable`;
      cell.appendChild(meta);
      grid.appendChild(cell);
    });
  }
})();
