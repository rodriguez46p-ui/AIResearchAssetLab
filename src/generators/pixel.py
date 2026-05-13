"""Procedural pixel-art generator for the habitat maintenance drone.

Aseprite/Libresprite-style sprite sheet built without Aseprite: every frame
is composed pixel-by-pixel onto a PIL image, then arranged into a 64x64
sprite sheet. The accompanying JSON file uses an Aseprite-compatible schema
so a downstream Godot importer can read it directly.

Frames:
  0  idle_0         neutral hover
  1  idle_1         neutral hover + blink
  2  scan_0         scanner beam left
  3  scan_1         scanner beam center
  4  scan_2         scanner beam right
  5  move_0         thruster on, slight forward lean
  6  move_1         thruster on, alt lean
  7  alert_0        red alert pulse

Output:
  assets/pixel/drone_spritesheet.png
  assets/pixel/drone_spritesheet.json
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

from src.palette import PALETTE, RGB


CELL = 64
COLS = 4
ROWS = 2


@dataclass(frozen=True)
class FrameSpec:
    name: str
    duration_ms: int
    tag: str


FRAMES: list[FrameSpec] = [
    FrameSpec("idle_0",  220, "idle"),
    FrameSpec("idle_1",  140, "idle"),
    FrameSpec("scan_0",  120, "scan"),
    FrameSpec("scan_1",  120, "scan"),
    FrameSpec("scan_2",  120, "scan"),
    FrameSpec("move_0",  100, "move"),
    FrameSpec("move_1",  100, "move"),
    FrameSpec("alert_0", 180, "alert"),
]


def _set(px, x: int, y: int, color):
    if 0 <= x < CELL and 0 <= y < CELL:
        px[x, y] = color


def _filled_rect(px, x0: int, y0: int, x1: int, y1: int, color):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            _set(px, x, y, color)


def _stroke_rect(px, x0: int, y0: int, x1: int, y1: int, color):
    for x in range(x0, x1 + 1):
        _set(px, x, y0, color)
        _set(px, x, y1, color)
    for y in range(y0, y1 + 1):
        _set(px, x0, y, color)
        _set(px, x1, y, color)


def _circle(px, cx: int, cy: int, r: int, color):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                _set(px, x, y, color)


def _disc_outline(px, cx: int, cy: int, r: int, color):
    last = None
    for ang_deg in range(0, 360, 4):
        import math
        a = math.radians(ang_deg)
        x = round(cx + math.cos(a) * r)
        y = round(cy + math.sin(a) * r)
        if last != (x, y):
            _set(px, x, y, color)
            last = (x, y)


def _draw_drone_body(px, *, lean: int = 0, eye_color=None, scanner_x: int | None = None,
                    thrust: bool = False, alert: bool = False) -> None:
    """The shared drone silhouette. Each frame layers small variations on top."""
    shell = RGB["bg_panel_lit"]
    shell_lit = RGB["surface_dim"]
    shell_hi = RGB["surface"]
    cyan = RGB["accent_cyan"]
    cyan_dim = RGB["accent_cyan_dim"]
    amber = RGB["accent_amber"]
    magenta = RGB["hazard_magenta"]
    eye = eye_color or cyan

    cx = 32 + lean
    cy = 26

    # Outer hull (rounded square approximated as filled rect + corner trims)
    _filled_rect(px, cx - 12, cy - 8, cx + 12, cy + 10, shell)
    # Top highlight
    _filled_rect(px, cx - 10, cy - 8, cx + 10, cy - 6, shell_lit)
    _filled_rect(px, cx - 9, cy - 8, cx + 9, cy - 8, shell_hi)
    # Bottom shadow
    _filled_rect(px, cx - 12, cy + 9, cx + 12, cy + 10, RGB["bg_panel"])
    # Round corners
    for (x, y) in ((cx - 12, cy - 8), (cx + 12, cy - 8), (cx - 12, cy + 10), (cx + 12, cy + 10)):
        _set(px, x, y, RGB["bg_void"])

    # Visor band
    _filled_rect(px, cx - 9, cy - 3, cx + 9, cy + 3, RGB["bg_void"])
    _filled_rect(px, cx - 8, cy - 2, cx + 8, cy + 2, RGB["ink"])
    # Eye / sensor
    _circle(px, cx, cy, 2, eye)
    _set(px, cx - 1, cy - 1, RGB["surface"])

    # Antennae
    _filled_rect(px, cx - 1, cy - 14, cx + 1, cy - 9, shell)
    _set(px, cx, cy - 14, cyan)

    # Side vents
    _filled_rect(px, cx - 14, cy - 1, cx - 13, cy + 5, cyan_dim)
    _filled_rect(px, cx + 13, cy - 1, cx + 14, cy + 5, cyan_dim)

    # Belly indicator
    _filled_rect(px, cx - 3, cy + 6, cx + 3, cy + 7, amber if not alert else magenta)

    # Hover rotors / thrusters
    rotor_y = cy + 12
    _filled_rect(px, cx - 12, rotor_y, cx - 6, rotor_y + 1, RGB["bg_panel_lit"])
    _filled_rect(px, cx + 6, rotor_y, cx + 12, rotor_y + 1, RGB["bg_panel_lit"])

    # Thruster glow
    if thrust:
        for r, col in ((2, amber), (1, RGB["accent_amber_dim"])):
            _circle(px, cx - 9, rotor_y + 4 + r, r, col)
            _circle(px, cx + 9, rotor_y + 4 + r, r, col)

    # Scanner beam
    if scanner_x is not None:
        beam_x = cx + scanner_x
        for i, alpha in enumerate(((200, cyan), (130, cyan_dim))):
            _filled_rect(px, beam_x - i, cy + 7, beam_x + i, cy + 14, alpha[1])
        # Floor ping
        _filled_rect(px, beam_x - 4, cy + 18, beam_x + 4, cy + 19, cyan_dim)

    # Alert ring
    if alert:
        _disc_outline(px, cx, cy + 2, 17, magenta)


def _draw_frame(frame_index: int) -> Image.Image:
    img = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    px = img.load()
    cyan = RGB["accent_cyan"]
    magenta = RGB["hazard_magenta"]

    if frame_index == 0:  # idle_0
        _draw_drone_body(px, eye_color=cyan)
    elif frame_index == 1:  # idle_1 (blink)
        _draw_drone_body(px, eye_color=RGB["bg_void"])
        # subtle eye flash dot
        _set(px, 32, 26, RGB["accent_cyan_dim"])
    elif frame_index == 2:  # scan_0
        _draw_drone_body(px, scanner_x=-6)
    elif frame_index == 3:  # scan_1
        _draw_drone_body(px, scanner_x=0)
    elif frame_index == 4:  # scan_2
        _draw_drone_body(px, scanner_x=6)
    elif frame_index == 5:  # move_0
        _draw_drone_body(px, lean=-1, thrust=True)
    elif frame_index == 6:  # move_1
        _draw_drone_body(px, lean=1, thrust=True)
    elif frame_index == 7:  # alert_0
        _draw_drone_body(px, eye_color=magenta, alert=True)

    return img


def build_sprite_sheet(out_dir: Path) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)

    sheet_w = CELL * COLS
    sheet_h = CELL * ROWS
    sheet = Image.new("RGBA", (sheet_w, sheet_h), (0, 0, 0, 0))

    frames_meta = []
    for i, spec in enumerate(FRAMES):
        col, row = i % COLS, i // COLS
        x, y = col * CELL, row * CELL
        frame_img = _draw_frame(i)
        sheet.paste(frame_img, (x, y), frame_img)
        frames_meta.append({
            "filename": f"{spec.name}.png",
            "frame": {"x": x, "y": y, "w": CELL, "h": CELL},
            "rotated": False,
            "trimmed": False,
            "spriteSourceSize": {"x": 0, "y": 0, "w": CELL, "h": CELL},
            "sourceSize": {"w": CELL, "h": CELL},
            "duration": spec.duration_ms,
        })

    sheet_path = out_dir / "drone_spritesheet.png"
    sheet.save(sheet_path)

    # Aseprite-compatible JSON
    json_path = out_dir / "drone_spritesheet.json"
    tags: list[dict] = []
    for tag in ("idle", "scan", "move", "alert"):
        indices = [i for i, fr in enumerate(FRAMES) if fr.tag == tag]
        if indices:
            tags.append({"name": tag, "from": min(indices), "to": max(indices), "direction": "forward"})
    json_path.write_text(
        json.dumps(
            {
                "frames": {fr.name: m for fr, m in zip(FRAMES, frames_meta)},
                "meta": {
                    "app": "AI Research Asset Lab pixel generator",
                    "version": "1.0",
                    "image": "drone_spritesheet.png",
                    "format": "RGBA8888",
                    "size": {"w": sheet_w, "h": sheet_h},
                    "scale": "1",
                    "frameTags": tags,
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return [
        {
            "id": "drone_spritesheet",
            "name": "Maintenance drone sprite sheet",
            "category": "pixel",
            "format": "png+json",
            "path": str(sheet_path.as_posix()),
            "metadata_path": str(json_path.as_posix()),
            "dimensions": [sheet_w, sheet_h],
            "frames": len(FRAMES),
            "frame_size": [CELL, CELL],
            "animations": [t["name"] for t in tags],
            "intended_use": "In-engine sprite for the habitat maintenance unit",
            "source_tool": "Libresprite/Aseprite-style pixel workflow (procedurally authored)",
            "license": "MIT",
            "tags": ["sprite", "character", "drone"],
        }
    ]


def main(out_root: Path) -> list[dict]:
    return build_sprite_sheet(out_root / "assets" / "pixel")
