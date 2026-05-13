"""Tiny software renderer for OBJ preview images.

Z-buffered painter that reads our Wavefront OBJ + MTL, projects every face
onto a 2D image, flat-shades it against a single directional light, and
saves a PNG. Pure NumPy + Pillow - no Blender, no OpenGL, no headless
browser. Output is intentionally low-poly-flat-shaded rather than
photorealistic, which suits the stylized art direction.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from src.palette import PALETTE, hex_to_rgb


@dataclass
class Material:
    name: str
    kd: tuple[float, float, float] = (0.6, 0.6, 0.6)
    ke: tuple[float, float, float] = (0.0, 0.0, 0.0)
    ks: tuple[float, float, float] = (0.2, 0.2, 0.2)


def parse_mtl(path: Path) -> dict[str, Material]:
    out: dict[str, Material] = {}
    current: Material | None = None
    if not path.exists():
        return out
    for raw in path.read_text(encoding="utf-8").splitlines():
        parts = raw.strip().split()
        if not parts:
            continue
        cmd, args = parts[0], parts[1:]
        if cmd == "newmtl":
            current = Material(args[0])
            out[args[0]] = current
        elif current is None:
            continue
        elif cmd == "Kd":
            current.kd = tuple(float(a) for a in args[:3])  # type: ignore[assignment]
        elif cmd == "Ke":
            current.ke = tuple(float(a) for a in args[:3])  # type: ignore[assignment]
        elif cmd == "Ks":
            current.ks = tuple(float(a) for a in args[:3])  # type: ignore[assignment]
    return out


def parse_obj(path: Path) -> tuple[list[tuple[float, float, float]],
                                   list[tuple[float, float, float]],
                                   list[tuple[str, list[tuple[int, int]]]],
                                   Path | None]:
    vertices: list[tuple[float, float, float]] = []
    normals: list[tuple[float, float, float]] = []
    faces: list[tuple[str, list[tuple[int, int]]]] = []
    current_material = "default"
    mtl_path: Path | None = None

    for raw in path.read_text(encoding="utf-8").splitlines():
        parts = raw.strip().split()
        if not parts:
            continue
        cmd, args = parts[0], parts[1:]
        if cmd == "v":
            vertices.append(tuple(float(a) for a in args[:3]))  # type: ignore[arg-type]
        elif cmd == "vn":
            normals.append(tuple(float(a) for a in args[:3]))  # type: ignore[arg-type]
        elif cmd == "usemtl":
            current_material = args[0]
        elif cmd == "mtllib":
            mtl_path = path.parent / args[0]
        elif cmd == "f":
            verts: list[tuple[int, int]] = []
            for token in args:
                pieces = token.split("/")
                vi = int(pieces[0]) - 1
                ni = int(pieces[2]) - 1 if len(pieces) >= 3 and pieces[2] else vi
                verts.append((vi, ni))
            faces.append((current_material, verts))

    return vertices, normals, faces, mtl_path


def _project(point: np.ndarray, focal: float, w: int, h: int) -> np.ndarray:
    """Perspective project a camera-space point to screen space."""
    z = max(point[2], 1e-3)
    sx = focal * point[0] / z + w / 2
    sy = -focal * point[1] / z + h / 2
    return np.array([sx, sy, z])


def _orbit_camera(yaw_deg: float, pitch_deg: float, distance: float) -> np.ndarray:
    """4x4 world->camera transform for an orbit camera looking at the origin."""
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    # Camera position
    cx = distance * math.cos(pitch) * math.sin(yaw)
    cy = distance * math.sin(pitch)
    cz = distance * math.cos(pitch) * math.cos(yaw)
    pos = np.array([cx, cy, cz])
    target = np.array([0.0, 0.0, 0.0])
    up = np.array([0.0, 1.0, 0.0])

    forward = target - pos
    forward = forward / (np.linalg.norm(forward) or 1)
    right = np.cross(up, forward)
    right = right / (np.linalg.norm(right) or 1)
    cam_up = np.cross(forward, right)

    # World->camera: rotate then translate
    rot = np.array([right, cam_up, forward])
    t = -rot @ pos
    M = np.eye(4)
    M[:3, :3] = rot
    M[:3, 3] = t
    return M


def render_obj(obj_path: Path, *, image_size: int = 512,
               yaw: float = 35.0, pitch: float = 18.0,
               distance_factor: float = 2.4) -> Image.Image:
    vertices, normals, faces, mtl_path = parse_obj(obj_path)
    materials = parse_mtl(mtl_path) if mtl_path else {}

    if not vertices:
        raise ValueError(f"No vertices in {obj_path}")

    v_arr = np.array(vertices, dtype=np.float64)
    n_arr = np.array(normals, dtype=np.float64) if normals else np.zeros((1, 3))

    # Auto-fit camera distance based on bounding sphere.
    center = (v_arr.max(axis=0) + v_arr.min(axis=0)) / 2
    v_arr = v_arr - center
    radius = float(np.linalg.norm(v_arr, axis=1).max())
    distance = radius * distance_factor

    M = _orbit_camera(yaw, pitch, distance)
    R = M[:3, :3]
    T = M[:3, 3]
    v_cam = v_arr @ R.T + T
    n_cam = n_arr @ R.T

    focal = image_size * 0.9
    W = H = image_size
    img = Image.new("RGB", (W, H), PALETTE.bg_void)
    draw = ImageDraw.Draw(img)

    # Soft background gradient
    grad = Image.new("RGB", (W, H))
    gd = grad.load()
    top = np.array(hex_to_rgb(PALETTE.bg_panel), dtype=np.float32)
    bot = np.array(hex_to_rgb(PALETTE.bg_void), dtype=np.float32)
    for y in range(H):
        t = y / (H - 1)
        c = (top * (1 - t) + bot * t).astype(np.uint8)
        for x in range(W):
            gd[x, y] = tuple(int(v) for v in c)
    img = grad
    draw = ImageDraw.Draw(img)

    # Subtle horizon line
    draw.line((0, H * 0.62, W, H * 0.62), fill=PALETTE.bg_panel_lit, width=1)

    light_dir = np.array([0.4, 0.8, 0.5])
    light_dir = light_dir / np.linalg.norm(light_dir)
    light_dir_cam = R @ light_dir

    # Build triangle list with depths for the painter (back-to-front sort).
    triangles: list[tuple[float, list[tuple[float, float]], tuple[int, int, int]]] = []

    for material_name, face_verts in faces:
        material = materials.get(material_name, Material(material_name))
        kd = np.array(material.kd)
        ke = np.array(material.ke)

        # Triangulate fan.
        if len(face_verts) < 3:
            continue
        anchor = face_verts[0]
        for i in range(1, len(face_verts) - 1):
            tri = [anchor, face_verts[i], face_verts[i + 1]]
            cam_pts = [v_cam[vi] for vi, _ in tri]
            # Behind-camera cull
            if any(p[2] < 0.05 for p in cam_pts):
                continue

            # Face normal (camera space) for back-face culling + flat shading.
            edge1 = cam_pts[1] - cam_pts[0]
            edge2 = cam_pts[2] - cam_pts[0]
            face_normal = np.cross(edge1, edge2)
            nlen = np.linalg.norm(face_normal)
            if nlen < 1e-8:
                continue
            face_normal = face_normal / nlen
            if face_normal[2] > 0:  # facing away from camera
                continue

            # Lambert shading + emissive contribution.
            lambert = max(0.0, -float(face_normal @ light_dir_cam))
            ambient = 0.18
            shade = ambient + 0.85 * lambert
            base = np.clip(kd * shade + ke, 0, 1) * 255
            color = tuple(int(v) for v in base)

            screen_pts = [_project(p, focal, W, H)[:2] for p in cam_pts]
            avg_z = sum(p[2] for p in cam_pts) / 3.0
            triangles.append((avg_z, [(p[0], p[1]) for p in screen_pts], color))

    # Painter: far to near.
    triangles.sort(key=lambda t: -t[0])
    for _z, pts, color in triangles:
        draw.polygon(pts, fill=color, outline=tuple(max(0, c - 22) for c in color))

    return img


def render_all_models(models_dir: Path, out_dir: Path) -> list[dict]:
    """Render every .obj in ``models_dir`` to a preview PNG in ``out_dir``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []

    # Per-model camera tuning so the framing reads well.
    camera_tuning = {
        "wall_panel": (15, 8, 2.1),
        "floor_tile": (30, 35, 2.3),
        "ai_core":    (28, 14, 2.4),
        "sensor_pod": (32, 8, 2.6),
        "crate":      (32, 16, 2.4),
        "drone":      (28, 18, 2.6),
    }

    for obj_path in sorted(models_dir.glob("*.obj")):
        model_id = obj_path.stem
        yaw, pitch, dist = camera_tuning.get(model_id, (30.0, 18.0, 2.4))
        img = render_obj(obj_path, image_size=640, yaw=yaw, pitch=pitch, distance_factor=dist)
        out_path = out_dir / f"render_{model_id}.png"
        img.save(out_path)
        entries.append({
            "id": f"render_{model_id}",
            "name": f"Preview render: {model_id}",
            "category": "render",
            "format": "png",
            "path": str(out_path.as_posix()),
            "source_model": str(obj_path.as_posix()),
            "dimensions": [img.width, img.height],
            "intended_use": "Portfolio preview",
            "source_tool": "Custom NumPy/Pillow software renderer",
            "license": "MIT",
            "tags": ["preview", "render"],
        })

    return entries
