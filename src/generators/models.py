"""Procedural 3D model generator (.obj + .mtl).

Six modular habitat props built from primitive boxes and cylinders, written
to clean Wavefront OBJ. Each model:

  * uses meters for scale (Blender / Godot convention),
  * has a single named object per file (no clutter for the importer),
  * references a shared ``habitat.mtl`` material library,
  * exports vertex normals so the Three.js viewer + software renderer don't
    have to recompute them.

Models:
  wall_panel.obj   - modular 2 m x 2 m wall section with bevelled inset
  floor_tile.obj   - 2 m x 2 m floor tile with raised border
  ai_core.obj      - 1.5 m AI core console with floating data ring
  sensor_pod.obj   - wall-mounted sensor pod with retractable lens
  crate.obj        - 1 m equipment crate with corner brackets
  drone.obj        - chunky 0.5 m maintenance drone matching the pixel art
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

from src.palette import PALETTE, hex_to_rgb


# ---------------------------------------------------------------------------
# Tiny mesh DSL - vertices + faces, with optional per-face material.
# ---------------------------------------------------------------------------


@dataclass
class Mesh:
    name: str
    vertices: list[tuple[float, float, float]] = field(default_factory=list)
    normals: list[tuple[float, float, float]] = field(default_factory=list)
    # Each face: (material, list of (vertex_index, normal_index))
    faces: list[tuple[str, list[tuple[int, int]]]] = field(default_factory=list)

    def add_vertex(self, x: float, y: float, z: float) -> int:
        self.vertices.append((x, y, z))
        return len(self.vertices)  # 1-indexed for OBJ

    def add_normal(self, nx: float, ny: float, nz: float) -> int:
        L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        self.normals.append((nx / L, ny / L, nz / L))
        return len(self.normals)

    def add_face(self, material: str, *vi_ni_pairs: tuple[int, int]) -> None:
        self.faces.append((material, list(vi_ni_pairs)))

    def add_box(
        self,
        cx: float, cy: float, cz: float,
        sx: float, sy: float, sz: float,
        material: str,
    ) -> None:
        """Add an axis-aligned box centered at (cx, cy, cz)."""
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        # 8 vertices (1..8)
        v = [
            self.add_vertex(cx - hx, cy - hy, cz - hz),
            self.add_vertex(cx + hx, cy - hy, cz - hz),
            self.add_vertex(cx + hx, cy + hy, cz - hz),
            self.add_vertex(cx - hx, cy + hy, cz - hz),
            self.add_vertex(cx - hx, cy - hy, cz + hz),
            self.add_vertex(cx + hx, cy - hy, cz + hz),
            self.add_vertex(cx + hx, cy + hy, cz + hz),
            self.add_vertex(cx - hx, cy + hy, cz + hz),
        ]
        # 6 normals
        n_x_pos = self.add_normal(1, 0, 0)
        n_x_neg = self.add_normal(-1, 0, 0)
        n_y_pos = self.add_normal(0, 1, 0)
        n_y_neg = self.add_normal(0, -1, 0)
        n_z_pos = self.add_normal(0, 0, 1)
        n_z_neg = self.add_normal(0, 0, -1)
        # 6 quad faces - CCW when viewed from outside
        self.add_face(material, (v[0], n_z_neg), (v[3], n_z_neg), (v[2], n_z_neg), (v[1], n_z_neg))  # back
        self.add_face(material, (v[4], n_z_pos), (v[5], n_z_pos), (v[6], n_z_pos), (v[7], n_z_pos))  # front
        self.add_face(material, (v[0], n_y_neg), (v[1], n_y_neg), (v[5], n_y_neg), (v[4], n_y_neg))  # bottom
        self.add_face(material, (v[3], n_y_pos), (v[7], n_y_pos), (v[6], n_y_pos), (v[2], n_y_pos))  # top
        self.add_face(material, (v[0], n_x_neg), (v[4], n_x_neg), (v[7], n_x_neg), (v[3], n_x_neg))  # left
        self.add_face(material, (v[1], n_x_pos), (v[2], n_x_pos), (v[6], n_x_pos), (v[5], n_x_pos))  # right

    def add_cylinder(
        self,
        cx: float, cy: float, cz: float,
        radius: float, height: float,
        material: str,
        segments: int = 16,
        axis: str = "y",
    ) -> None:
        """Add a capped cylinder centered at (cx, cy, cz) along the given axis."""
        h = height / 2
        ring_bottom: list[int] = []
        ring_top: list[int] = []
        normals_side: list[int] = []
        for i in range(segments):
            theta = 2 * math.pi * i / segments
            c, s = math.cos(theta), math.sin(theta)
            if axis == "y":
                ring_bottom.append(self.add_vertex(cx + radius * c, cy - h, cz + radius * s))
                ring_top.append(self.add_vertex(cx + radius * c, cy + h, cz + radius * s))
                normals_side.append(self.add_normal(c, 0, s))
            elif axis == "z":
                ring_bottom.append(self.add_vertex(cx + radius * c, cy + radius * s, cz - h))
                ring_top.append(self.add_vertex(cx + radius * c, cy + radius * s, cz + h))
                normals_side.append(self.add_normal(c, s, 0))
            else:  # x
                ring_bottom.append(self.add_vertex(cx - h, cy + radius * c, cz + radius * s))
                ring_top.append(self.add_vertex(cx + h, cy + radius * c, cz + radius * s))
                normals_side.append(self.add_normal(0, c, s))

        # Side faces
        for i in range(segments):
            ni = (i + 1) % segments
            self.add_face(
                material,
                (ring_bottom[i],  normals_side[i]),
                (ring_bottom[ni], normals_side[ni]),
                (ring_top[ni],    normals_side[ni]),
                (ring_top[i],     normals_side[i]),
            )

        # Cap normals
        if axis == "y":
            n_lo = self.add_normal(0, -1, 0)
            n_hi = self.add_normal(0,  1, 0)
        elif axis == "z":
            n_lo = self.add_normal(0, 0, -1)
            n_hi = self.add_normal(0, 0,  1)
        else:
            n_lo = self.add_normal(-1, 0, 0)
            n_hi = self.add_normal( 1, 0, 0)

        # Caps as fans (triangulated)
        center_bot = self.add_vertex(cx, cy - h, cz) if axis == "y" else (
            self.add_vertex(cx, cy, cz - h) if axis == "z" else self.add_vertex(cx - h, cy, cz)
        )
        center_top = self.add_vertex(cx, cy + h, cz) if axis == "y" else (
            self.add_vertex(cx, cy, cz + h) if axis == "z" else self.add_vertex(cx + h, cy, cz)
        )

        for i in range(segments):
            ni = (i + 1) % segments
            self.add_face(material, (center_bot, n_lo), (ring_bottom[ni], n_lo), (ring_bottom[i], n_lo))
            self.add_face(material, (center_top, n_hi), (ring_top[i], n_hi),    (ring_top[ni], n_hi))


def write_obj(mesh: Mesh, path: Path, *, mtl_lib: str | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    lines.append(f"# AI Research Asset Lab - {mesh.name}")
    if mtl_lib:
        lines.append(f"mtllib {mtl_lib}")
    lines.append(f"o {mesh.name}")
    for x, y, z in mesh.vertices:
        lines.append(f"v {x:.4f} {y:.4f} {z:.4f}")
    for nx, ny, nz in mesh.normals:
        lines.append(f"vn {nx:.4f} {ny:.4f} {nz:.4f}")

    current_material: str | None = None
    for material, verts in mesh.faces:
        if material != current_material:
            lines.append(f"usemtl {material}")
            current_material = material
        face = " ".join(f"{v}//{n}" for v, n in verts)
        lines.append(f"f {face}")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_material_library(out_path: Path) -> None:
    """Shared .mtl file every model references."""
    def m(name: str, kd: str, *, ks: str = "#222222", emit: str = "#000000", ns: int = 32) -> str:
        kd_rgb = [c / 255.0 for c in hex_to_rgb(kd)]
        ks_rgb = [c / 255.0 for c in hex_to_rgb(ks)]
        ke_rgb = [c / 255.0 for c in hex_to_rgb(emit)]
        return (
            f"newmtl {name}\n"
            f"Ka 0.1 0.1 0.1\n"
            f"Kd {kd_rgb[0]:.4f} {kd_rgb[1]:.4f} {kd_rgb[2]:.4f}\n"
            f"Ks {ks_rgb[0]:.4f} {ks_rgb[1]:.4f} {ks_rgb[2]:.4f}\n"
            f"Ke {ke_rgb[0]:.4f} {ke_rgb[1]:.4f} {ke_rgb[2]:.4f}\n"
            f"Ns {ns}\n"
            f"d 1.0\n"
            f"illum 2\n\n"
        )

    body = "# AI Research Asset Lab - shared materials\n\n"
    body += m("hull_dark",   PALETTE.bg_panel,     ns=24)
    body += m("hull_light",  PALETTE.bg_panel_lit, ns=24)
    body += m("trim_cyan",   PALETTE.accent_cyan_dim, emit=PALETTE.accent_cyan, ns=64)
    body += m("emissive_cyan", PALETTE.accent_cyan, emit=PALETTE.accent_cyan, ns=128)
    body += m("trim_amber",  PALETTE.accent_amber, emit=PALETTE.accent_amber, ns=64)
    body += m("hazard",      PALETTE.hazard_magenta, emit=PALETTE.hazard_magenta, ns=32)
    body += m("surface",     PALETTE.surface,      ns=8)
    body += m("ink",         PALETTE.ink,          ns=16)

    out_path.write_text(body, encoding="utf-8")


# ---------------------------------------------------------------------------
# Six model builders
# ---------------------------------------------------------------------------


def build_wall_panel() -> Mesh:
    m = Mesh("wall_panel")
    # 2m wide, 2.5m tall, 0.15m deep
    m.add_box(0, 1.25, 0, 2.0, 2.5, 0.15, "hull_dark")
    # Recessed inset
    m.add_box(0, 1.25, 0.075, 1.6, 1.9, 0.04, "hull_light")
    # Cyan trim strip near the top
    m.add_box(0, 2.05, 0.10, 1.6, 0.06, 0.02, "emissive_cyan")
    # Two amber bolts at the bottom corners
    m.add_cylinder(-0.85, 0.10, 0.10, 0.04, 0.02, "trim_amber", segments=12, axis="z")
    m.add_cylinder( 0.85, 0.10, 0.10, 0.04, 0.02, "trim_amber", segments=12, axis="z")
    return m


def build_floor_tile() -> Mesh:
    m = Mesh("floor_tile")
    m.add_box(0, 0, 0, 2.0, 0.10, 2.0, "hull_dark")
    # Raised border
    m.add_box(0,  0.06,  0.97, 2.0, 0.04, 0.06, "hull_light")
    m.add_box(0,  0.06, -0.97, 2.0, 0.04, 0.06, "hull_light")
    m.add_box( 0.97, 0.06, 0, 0.06, 0.04, 2.0, "hull_light")
    m.add_box(-0.97, 0.06, 0, 0.06, 0.04, 2.0, "hull_light")
    # Cyan inset cross
    m.add_box(0, 0.052, 0, 0.10, 0.005, 0.6, "emissive_cyan")
    m.add_box(0, 0.052, 0, 0.6,  0.005, 0.10, "emissive_cyan")
    return m


def build_ai_core() -> Mesh:
    m = Mesh("ai_core")
    # Base pedestal
    m.add_box(0, 0.15, 0, 1.4, 0.30, 1.0, "hull_dark")
    m.add_box(0, 0.32, 0, 1.2, 0.04, 0.8, "hull_light")
    # Angled console body
    m.add_box(0, 0.65, -0.05, 1.0, 0.50, 0.60, "hull_dark")
    # Glowing front screen
    m.add_box(0, 0.65, 0.27, 0.8, 0.40, 0.02, "emissive_cyan")
    # Vertical AI column
    m.add_cylinder(0, 1.30, -0.15, 0.20, 1.30, "hull_light", segments=24)
    # Floating ring (data crystal)
    m.add_cylinder(0, 1.90, -0.15, 0.42, 0.06, "emissive_cyan", segments=32)
    m.add_cylinder(0, 1.90, -0.15, 0.32, 0.10, "trim_cyan",     segments=24)
    # Amber side strips on the pedestal
    m.add_box( 0.71, 0.18,  0, 0.02, 0.10, 0.6, "trim_amber")
    m.add_box(-0.71, 0.18,  0, 0.02, 0.10, 0.6, "trim_amber")
    return m


def build_sensor_pod() -> Mesh:
    m = Mesh("sensor_pod")
    # Wall plate
    m.add_box(0, 0, 0, 0.60, 0.40, 0.05, "hull_dark")
    # Pod sphere approximated as stacked cylinders for low-poly look
    m.add_cylinder(0, 0, 0.20, 0.18, 0.22, "hull_light", segments=16, axis="z")
    m.add_cylinder(0, 0, 0.32, 0.14, 0.08, "hull_dark",  segments=16, axis="z")
    # Lens
    m.add_cylinder(0, 0, 0.37, 0.09, 0.02, "emissive_cyan", segments=16, axis="z")
    # Mounting bolts
    for dx in (-0.25, 0.25):
        for dy in (-0.16, 0.16):
            m.add_cylinder(dx, dy, 0.03, 0.025, 0.02, "trim_amber", segments=10, axis="z")
    return m


def build_crate() -> Mesh:
    m = Mesh("crate")
    # Main body
    m.add_box(0, 0.5, 0, 1.0, 1.0, 1.0, "hull_dark")
    # Top recess
    m.add_box(0, 1.005, 0, 0.85, 0.02, 0.85, "hull_light")
    # Reinforcement bands
    m.add_box(0, 0.50, 0.51, 1.02, 0.10, 0.02, "hull_light")
    m.add_box(0, 0.50, -0.51, 1.02, 0.10, 0.02, "hull_light")
    m.add_box(0.51, 0.50, 0, 0.02, 0.10, 1.02, "hull_light")
    m.add_box(-0.51, 0.50, 0, 0.02, 0.10, 1.02, "hull_light")
    # Corner brackets (8 cubes)
    for sx in (-0.5, 0.5):
        for sy in (0.05, 0.95):
            for sz in (-0.5, 0.5):
                m.add_box(sx * 0.95, sy, sz * 0.95, 0.10, 0.10, 0.10, "trim_cyan")
    # Hazard stripe stripe on the front
    m.add_box(0, 0.20, 0.51, 0.85, 0.06, 0.02, "trim_amber")
    return m


def build_drone() -> Mesh:
    m = Mesh("drone")
    # Hull
    m.add_box(0, 0.50, 0, 0.50, 0.34, 0.36, "hull_light")
    # Visor band
    m.add_box(0, 0.52, 0.19, 0.44, 0.12, 0.02, "ink")
    # Eye lens
    m.add_cylinder(0, 0.52, 0.21, 0.05, 0.02, "emissive_cyan", segments=16, axis="z")
    # Antennae
    m.add_box(0, 0.74, 0, 0.04, 0.10, 0.04, "hull_dark")
    m.add_cylinder(0, 0.82, 0, 0.03, 0.04, "emissive_cyan", segments=12)
    # Side vents
    m.add_box(-0.26, 0.50, 0, 0.04, 0.20, 0.20, "trim_cyan")
    m.add_box( 0.26, 0.50, 0, 0.04, 0.20, 0.20, "trim_cyan")
    # Rotor arms + rotors (4 thrusters)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ax = sx * 0.30
            az = sz * 0.28
            m.add_cylinder(ax, 0.32, az, 0.04, 0.08, "hull_dark", segments=10)
            m.add_cylinder(ax, 0.24, az, 0.12, 0.02, "hull_light", segments=14)
            m.add_cylinder(ax, 0.22, az, 0.08, 0.02, "emissive_cyan", segments=14)
    # Belly indicator
    m.add_box(0, 0.31, 0, 0.08, 0.02, 0.08, "trim_amber")
    return m


# ---------------------------------------------------------------------------
# Pipeline entry
# ---------------------------------------------------------------------------


def main(out_root: Path) -> list[dict]:
    out_dir = out_root / "assets" / "models"
    out_dir.mkdir(parents=True, exist_ok=True)
    mtl_path = out_dir / "habitat.mtl"
    write_material_library(mtl_path)

    # ``slug`` drives the filename; manifest ID is namespaced (model_<slug>).
    builders = [
        ("wall_panel", "Modular wall panel", build_wall_panel(),
         "Stackable 2 m x 2.5 m wall section. Pair with floor_tile for full rooms."),
        ("floor_tile", "Floor tile",         build_floor_tile(),
         "2 m x 2 m floor tile with raised border and cyan inset cross."),
        ("ai_core",    "AI core console",    build_ai_core(),
         "Centerpiece prop: pedestal + console + floating data ring."),
        ("sensor_pod", "Sensor pod",         build_sensor_pod(),
         "Wall-mounted pod with emissive lens. Mounts to wall_panel."),
        ("crate",      "Equipment crate",    build_crate(),
         "1 m equipment crate with hazard stripe and corner brackets."),
        ("drone",      "Maintenance drone",  build_drone(),
         "Low-poly drone matching the pixel-art character."),
    ]

    entries: list[dict] = []
    for slug, name, mesh, intended_use in builders:
        path = out_dir / f"{slug}.obj"
        write_obj(mesh, path, mtl_lib="habitat.mtl")
        # Triangulated face count for the manifest: quads count as 2.
        tri_count = sum(max(1, len(face_verts) - 2) for _, face_verts in mesh.faces)
        entries.append({
            "id": f"model_{slug}",
            "name": name,
            "category": "model",
            "format": "obj",
            "path": str(path.as_posix()),
            "material_library": str(mtl_path.as_posix()),
            "vertex_count": len(mesh.vertices),
            "triangle_count": tri_count,
            "intended_use": intended_use,
            "source_tool": "Blender-style modular workflow (procedurally authored, exports clean OBJ + MTL)",
            "license": "MIT",
            "tags": ["modular", "sci-fi", "habitat"],
        })

    # Add the .mtl as its own manifest entry.
    entries.append({
        "id": "habitat_mtl",
        "name": "Habitat material library",
        "category": "model",
        "format": "mtl",
        "path": str(mtl_path.as_posix()),
        "intended_use": "Shared material library referenced by all models",
        "source_tool": "Hand-authored Wavefront MTL",
        "license": "MIT",
        "tags": ["materials"],
    })

    return entries
