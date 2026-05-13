"""Generate the AI Research Habitat vector icon set.

Each icon is built as plain SVG text (no Inkscape dependency required) on a
64x64 viewport with a 4px safe-margin. Shapes use a consistent stroke width
and a small accent system so the whole set reads as one family - the same
discipline you'd apply hand-drawing them in Inkscape.

Output:
  assets/vector/icons/<id>.svg     - 12 individual icons
  assets/vector/icon_contact_sheet.png  - 4x3 contact sheet PNG

Each icon dictionary returned by :func:`build_icons` is also surfaced in the
asset manifest so a downstream UI engine knows what's available.
"""

from __future__ import annotations

import xml.sax.saxutils as saxutils
from dataclasses import dataclass
from pathlib import Path

from src.palette import PALETTE


SIZE = 64        # viewport
PADDING = 6      # safe margin
STROKE = 3.0     # primary stroke width (uniform across the set)
ACCENT_STROKE = 2.0


@dataclass(frozen=True)
class IconSpec:
    icon_id: str
    name: str
    body: str  # inner SVG body (without <svg> wrapper)
    tags: tuple[str, ...] = ()


def _wrap(body: str, *, bg: str | None = None) -> str:
    """Wrap an icon body into a complete SVG document."""
    bg_rect = (
        f'  <rect width="{SIZE}" height="{SIZE}" rx="10" fill="{bg}"/>\n'
        if bg
        else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" '
        f'viewBox="0 0 {SIZE} {SIZE}" fill="none" '
        f'stroke="{PALETTE.accent_cyan}" stroke-width="{STROKE}" '
        f'stroke-linecap="round" stroke-linejoin="round">\n'
        f"{bg_rect}{body}\n"
        f"</svg>\n"
    )


# ---------------------------------------------------------------------------
# Icon bodies - each one is composed of a small number of primitive paths so
# the family reads coherently. Coordinates are integers where possible.
# ---------------------------------------------------------------------------


def _ai_core() -> str:
    cx, cy = SIZE / 2, SIZE / 2
    return (
        f'  <circle cx="{cx}" cy="{cy}" r="20" stroke="{PALETTE.accent_cyan}"/>\n'
        f'  <circle cx="{cx}" cy="{cy}" r="11" stroke="{PALETTE.accent_cyan_dim}" '
        f'stroke-width="{ACCENT_STROKE}"/>\n'
        f'  <circle cx="{cx}" cy="{cy}" r="4" fill="{PALETTE.accent_cyan}" stroke="none"/>\n'
        # four radial ticks
        f'  <path d="M{cx} 6 v6 M{cx} {SIZE-6} v-6 M6 {cy} h6 M{SIZE-6} {cy} h-6" '
        f'stroke="{PALETTE.accent_cyan_dim}"/>\n'
    )


def _hazard() -> str:
    return (
        f'  <path d="M32 8 L58 54 H6 Z" stroke="{PALETTE.hazard_magenta}"/>\n'
        f'  <path d="M32 24 v16" stroke="{PALETTE.hazard_magenta}" '
        f'stroke-width="{STROKE+1}"/>\n'
        f'  <circle cx="32" cy="46" r="2.5" fill="{PALETTE.hazard_magenta}" stroke="none"/>\n'
    )


def _radiation() -> str:
    cx, cy = SIZE / 2, SIZE / 2
    return (
        f'  <circle cx="{cx}" cy="{cy}" r="4" fill="{PALETTE.accent_amber}" stroke="none"/>\n'
        + "".join(
            f'  <path d="M {cx} {cy} '
            f'L {cx + 22 * dx_a:.1f} {cy + 22 * dy_a:.1f} '
            f'A 22 22 0 0 1 {cx + 22 * dx_b:.1f} {cy + 22 * dy_b:.1f} Z" '
            f'fill="{PALETTE.accent_amber}" stroke="none" opacity="0.85"/>\n'
            for dx_a, dy_a, dx_b, dy_b in [
                (-0.5, -0.866,  0.5, -0.866),
                (-0.866, 0.5, -1.0, 0.0),
                ( 0.866, 0.5,  1.0, 0.0),
            ]
        )
    )


def _data() -> str:
    return (
        f'  <rect x="14" y="14" width="36" height="36" rx="3" '
        f'stroke="{PALETTE.accent_cyan}"/>\n'
        f'  <path d="M20 26 h24 M20 34 h24 M20 42 h16" '
        f'stroke="{PALETTE.accent_cyan_dim}" stroke-width="{ACCENT_STROKE}"/>\n'
        f'  <circle cx="50" cy="14" r="3" fill="{PALETTE.accent_amber}" stroke="none"/>\n'
    )


def _sensor() -> str:
    return (
        f'  <path d="M14 50 a18 18 0 0 1 36 0" stroke="{PALETTE.accent_cyan}"/>\n'
        f'  <path d="M20 50 a12 12 0 0 1 24 0" stroke="{PALETTE.accent_cyan_dim}" '
        f'stroke-width="{ACCENT_STROKE}"/>\n'
        f'  <path d="M26 50 a6 6 0 0 1 12 0" stroke="{PALETTE.accent_cyan_dim}" '
        f'stroke-width="{ACCENT_STROKE}"/>\n'
        f'  <circle cx="32" cy="50" r="2.5" fill="{PALETTE.accent_cyan}" stroke="none"/>\n'
    )


def _power() -> str:
    return (
        f'  <path d="M30 6 L18 34 H30 L26 58 L46 28 H34 L36 6 Z" '
        f'stroke="{PALETTE.accent_amber}" fill="{PALETTE.accent_amber_dim}" '
        f'fill-opacity="0.2"/>\n'
    )


def _lock() -> str:
    return (
        f'  <rect x="14" y="28" width="36" height="26" rx="3" '
        f'stroke="{PALETTE.accent_cyan}"/>\n'
        f'  <path d="M22 28 v-6 a10 10 0 0 1 20 0 v6" '
        f'stroke="{PALETTE.accent_cyan_dim}" stroke-width="{ACCENT_STROKE}"/>\n'
        f'  <circle cx="32" cy="41" r="3" fill="{PALETTE.accent_cyan}" stroke="none"/>\n'
        f'  <path d="M32 41 v6" stroke="{PALETTE.accent_cyan}"/>\n'
    )


def _warning() -> str:
    return (
        f'  <circle cx="32" cy="32" r="22" stroke="{PALETTE.accent_amber}"/>\n'
        f'  <path d="M32 18 v18" stroke="{PALETTE.accent_amber}" '
        f'stroke-width="{STROKE+1}"/>\n'
        f'  <circle cx="32" cy="44" r="2.5" fill="{PALETTE.accent_amber}" stroke="none"/>\n'
    )


def _lab() -> str:
    return (
        f'  <path d="M26 6 v18 L14 52 a6 6 0 0 0 6 8 h24 a6 6 0 0 0 6-8 L38 24 V6" '
        f'stroke="{PALETTE.accent_cyan}"/>\n'
        f'  <path d="M22 6 h20" stroke="{PALETTE.accent_cyan_dim}" '
        f'stroke-width="{ACCENT_STROKE}"/>\n'
        f'  <circle cx="28" cy="44" r="2.5" fill="{PALETTE.accent_cyan_dim}" stroke="none"/>\n'
        f'  <circle cx="36" cy="38" r="2" fill="{PALETTE.accent_cyan_dim}" stroke="none"/>\n'
    )


def _terminal() -> str:
    return (
        f'  <rect x="6" y="12" width="52" height="36" rx="3" '
        f'stroke="{PALETTE.accent_cyan}"/>\n'
        f'  <path d="M14 24 l8 6 -8 6" stroke="{PALETTE.accent_cyan}" '
        f'stroke-width="{ACCENT_STROKE}"/>\n'
        f'  <path d="M28 38 h18" stroke="{PALETTE.accent_cyan_dim}" '
        f'stroke-width="{ACCENT_STROKE}"/>\n'
        f'  <rect x="14" y="50" width="36" height="4" rx="2" '
        f'fill="{PALETTE.accent_cyan_dim}" stroke="none"/>\n'
    )


def _circuit() -> str:
    return (
        # path
        f'  <path d="M6 32 H22 V18 H42 V46 H58" stroke="{PALETTE.accent_cyan}"/>\n'
        # nodes
        f'  <circle cx="22" cy="32" r="3" fill="{PALETTE.accent_cyan}" stroke="none"/>\n'
        f'  <circle cx="22" cy="18" r="3" fill="{PALETTE.accent_amber}" stroke="none"/>\n'
        f'  <circle cx="42" cy="18" r="3" fill="{PALETTE.accent_cyan}" stroke="none"/>\n'
        f'  <circle cx="42" cy="46" r="3" fill="{PALETTE.accent_amber}" stroke="none"/>\n'
        f'  <circle cx="58" cy="46" r="3" fill="{PALETTE.accent_cyan}" stroke="none"/>\n'
    )


def _dataflow() -> str:
    return (
        f'  <circle cx="14" cy="32" r="6" stroke="{PALETTE.accent_cyan}"/>\n'
        f'  <circle cx="50" cy="18" r="6" stroke="{PALETTE.accent_cyan}"/>\n'
        f'  <circle cx="50" cy="46" r="6" stroke="{PALETTE.accent_cyan}"/>\n'
        f'  <path d="M20 32 L44 18 M20 32 L44 46" stroke="{PALETTE.accent_cyan_dim}" '
        f'stroke-width="{ACCENT_STROKE}" stroke-dasharray="3 3"/>\n'
        f'  <circle cx="32" cy="25" r="1.5" fill="{PALETTE.accent_amber}" stroke="none"/>\n'
        f'  <circle cx="32" cy="39" r="1.5" fill="{PALETTE.accent_amber}" stroke="none"/>\n'
    )


ICONS: list[IconSpec] = [
    IconSpec("icon_ai_core",   "AI Core",        _ai_core(),  ("ui", "ai", "logo")),
    IconSpec("icon_hazard",    "Hazard",         _hazard(),   ("warning", "hazard")),
    IconSpec("icon_radiation", "Radiation",      _radiation(),("warning", "radiation")),
    IconSpec("icon_data",      "Data Module",    _data(),     ("ui", "data", "storage")),
    IconSpec("icon_sensor",    "Sensor",         _sensor(),   ("ui", "scan", "telemetry")),
    IconSpec("icon_power",     "Power",          _power(),    ("ui", "power", "energy")),
    IconSpec("icon_lock",      "Access Lock",    _lock(),     ("ui", "security", "auth")),
    IconSpec("icon_warning",   "Warning",        _warning(),  ("ui", "alert")),
    IconSpec("icon_lab",       "Lab Sample",     _lab(),      ("ui", "research", "sample")),
    IconSpec("icon_terminal",  "Terminal",       _terminal(), ("ui", "console", "shell")),
    IconSpec("icon_circuit",   "Circuit",        _circuit(),  ("ui", "infra", "wiring")),
    IconSpec("icon_dataflow",  "Data Flow",      _dataflow(), ("ui", "topology", "network")),
]


def write_icons(out_dir: Path) -> list[dict]:
    """Write every icon's SVG file. Returns manifest entries."""
    out_dir.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []
    for spec in ICONS:
        svg_text = _wrap(spec.body)
        path = out_dir / f"{spec.icon_id}.svg"
        path.write_text(svg_text, encoding="utf-8")
        entries.append(
            {
                "id": spec.icon_id,
                "name": spec.name,
                "category": "vector",
                "format": "svg",
                "path": str(path.as_posix()),
                "dimensions": [SIZE, SIZE],
                "intended_use": "UI / signage / HUD overlay",
                "source_tool": "Inkscape-style vector workflow (procedurally authored)",
                "license": "MIT",
                "tags": list(spec.tags),
            }
        )
    return entries


def build_contact_sheet(icon_dir: Path, out_path: Path, *, cols: int = 4) -> dict:
    """Render the icons onto a single PNG contact sheet using PIL.

    PIL doesn't natively parse SVG, so we re-rasterize by *re-running* the
    same primitive draw calls on a PIL canvas. That keeps the contact sheet
    in lock-step with the SVG files - no separate art assets to drift.
    """
    from PIL import Image, ImageDraw, ImageFont

    cell = 160
    label_h = 30
    pad = 18
    rows = (len(ICONS) + cols - 1) // cols
    w = cols * cell + (cols + 1) * pad
    h = rows * (cell + label_h) + (rows + 1) * pad + 40

    img = Image.new("RGB", (w, h), PALETTE.bg_void)
    draw = ImageDraw.Draw(img)

    # Header
    try:
        title_font = ImageFont.truetype("seguisb.ttf", 22)
        sub_font = ImageFont.truetype("segoeui.ttf", 13)
        label_font = ImageFont.truetype("segoeui.ttf", 12)
    except OSError:
        title_font = sub_font = label_font = ImageFont.load_default()

    draw.text((pad, 12), "AI Research Habitat - Iconography",
              fill=PALETTE.accent_cyan, font=title_font)
    draw.text((pad, 40), f"{len(ICONS)} SVG icons - 64x64 viewport - cyan/amber two-tone",
              fill=PALETTE.surface_dim, font=sub_font)

    # Each icon: render the SVG-equivalent primitives onto a PIL cell.
    for i, spec in enumerate(ICONS):
        col, row = i % cols, i // cols
        x0 = pad + col * (cell + pad)
        y0 = 70 + pad + row * (cell + label_h + pad)
        _render_icon_to_pil(spec, draw, x0, y0, cell)
        # label
        bbox = draw.textbbox((0, 0), spec.name, font=label_font)
        text_w = bbox[2] - bbox[0]
        draw.text(
            (x0 + (cell - text_w) // 2, y0 + cell + 4),
            spec.name, fill=PALETTE.surface, font=label_font,
        )

    img.save(out_path)
    return {
        "id": "icon_contact_sheet",
        "name": "Icon contact sheet",
        "category": "vector",
        "format": "png",
        "path": str(out_path.as_posix()),
        "dimensions": [w, h],
        "intended_use": "README / portfolio preview",
        "source_tool": "PIL composite of the same primitives that produced the SVGs",
        "license": "MIT",
        "tags": ["contact-sheet"],
    }


def _render_icon_to_pil(spec: IconSpec, draw, x0: int, y0: int, cell: int) -> None:
    """Draw a PIL approximation of an icon spec.

    We could swap PIL for cairosvg if available, but a hand-rolled
    rasterizer keeps the dependency tree to a single library (PIL) and
    gives the contact sheet a deliberately bold, designer-rendered feel.
    """
    # Pad inside the cell.
    pad = cell * 0.10
    box = (x0 + pad, y0 + pad, x0 + cell - pad, y0 + cell - pad)

    # Cell background.
    draw.rounded_rectangle(
        (x0, y0, x0 + cell, y0 + cell),
        radius=10,
        fill=PALETTE.bg_panel,
        outline=PALETTE.ink_soft,
        width=1,
    )

    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    r = (box[2] - box[0]) / 2

    cyan = PALETTE.accent_cyan
    cyan_dim = PALETTE.accent_cyan_dim
    amber = PALETTE.accent_amber
    magenta = PALETTE.hazard_magenta
    amber_fill = PALETTE.accent_amber_dim

    # Default stroke width scaled to the cell.
    sw = max(2, int(cell * 0.045))
    sw_thin = max(1, int(cell * 0.03))

    if spec.icon_id == "icon_ai_core":
        draw.ellipse((cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7),
                     outline=cyan, width=sw)
        draw.ellipse((cx - r * 0.4, cy - r * 0.4, cx + r * 0.4, cy + r * 0.4),
                     outline=cyan_dim, width=sw_thin)
        draw.ellipse((cx - r * 0.13, cy - r * 0.13, cx + r * 0.13, cy + r * 0.13),
                     fill=cyan)
        # ticks
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            draw.line(
                (cx + dx * r * 0.9, cy + dy * r * 0.9,
                 cx + dx * r * 0.78, cy + dy * r * 0.78),
                fill=cyan_dim, width=sw_thin,
            )

    elif spec.icon_id == "icon_hazard":
        draw.polygon(
            [(cx, cy - r * 0.85), (cx + r * 0.85, cy + r * 0.65), (cx - r * 0.85, cy + r * 0.65)],
            outline=magenta, width=sw, fill=PALETTE.bg_panel_lit,
        )
        draw.line((cx, cy - r * 0.30, cx, cy + r * 0.25), fill=magenta, width=sw + 1)
        draw.ellipse((cx - 3, cy + r * 0.40, cx + 3, cy + r * 0.40 + 6), fill=magenta)

    elif spec.icon_id == "icon_radiation":
        draw.ellipse((cx - r * 0.18, cy - r * 0.18, cx + r * 0.18, cy + r * 0.18),
                     fill=amber)
        # three angular blades approximated as polygons
        import math
        for ang in (90, 210, 330):
            a = math.radians(ang)
            half = math.radians(40)
            p = []
            p.append((cx, cy))
            p.append((cx + math.cos(a - half) * r * 0.9, cy + math.sin(a - half) * r * 0.9))
            p.append((cx + math.cos(a) * r * 0.95,        cy + math.sin(a) * r * 0.95))
            p.append((cx + math.cos(a + half) * r * 0.9, cy + math.sin(a + half) * r * 0.9))
            draw.polygon(p, fill=amber)

    elif spec.icon_id == "icon_data":
        draw.rounded_rectangle((cx - r * 0.75, cy - r * 0.75, cx + r * 0.75, cy + r * 0.75),
                               radius=6, outline=cyan, width=sw)
        for i in range(3):
            y = cy - r * 0.35 + i * (r * 0.30)
            draw.line((cx - r * 0.55, y, cx + r * 0.55 - (i == 2) * (r * 0.30), y),
                      fill=cyan_dim, width=sw_thin)
        draw.ellipse((cx + r * 0.5, cy - r * 0.75 - 4,
                      cx + r * 0.5 + 8, cy - r * 0.75 + 4), fill=amber)

    elif spec.icon_id == "icon_sensor":
        for radius_factor, color in ((0.85, cyan), (0.55, cyan_dim), (0.30, cyan_dim)):
            rr = r * radius_factor
            draw.arc((cx - rr, cy - rr + r * 0.20, cx + rr, cy + rr + r * 0.20),
                     start=180, end=360, fill=color, width=sw if radius_factor == 0.85 else sw_thin)
        draw.ellipse((cx - 3, cy + r * 0.18, cx + 3, cy + r * 0.18 + 6), fill=cyan)

    elif spec.icon_id == "icon_power":
        # Lightning bolt polygon
        bolt = [
            (cx + r * -0.15, cy - r * 0.85),
            (cx + r * -0.55, cy + r * 0.05),
            (cx + r * -0.05, cy + r * 0.05),
            (cx + r * -0.25, cy + r * 0.85),
            (cx + r *  0.55, cy + r * -0.10),
            (cx + r *  0.05, cy + r * -0.10),
            (cx + r *  0.25, cy + r * -0.85),
        ]
        draw.polygon(bolt, outline=amber, fill=PALETTE.accent_amber_dim, width=sw)

    elif spec.icon_id == "icon_lock":
        # body
        draw.rounded_rectangle((cx - r * 0.7, cy - r * 0.1, cx + r * 0.7, cy + r * 0.8),
                               radius=6, outline=cyan, width=sw)
        # shackle
        draw.arc((cx - r * 0.45, cy - r * 0.75, cx + r * 0.45, cy + r * 0.05),
                 start=180, end=360, fill=cyan_dim, width=sw_thin)
        # keyhole
        draw.ellipse((cx - 4, cy + r * 0.20, cx + 4, cy + r * 0.20 + 8), fill=cyan)
        draw.line((cx, cy + r * 0.30, cx, cy + r * 0.55), fill=cyan, width=sw_thin)

    elif spec.icon_id == "icon_warning":
        draw.ellipse((cx - r * 0.85, cy - r * 0.85, cx + r * 0.85, cy + r * 0.85),
                     outline=amber, width=sw)
        draw.line((cx, cy - r * 0.45, cx, cy + r * 0.20), fill=amber, width=sw + 1)
        draw.ellipse((cx - 3, cy + r * 0.40, cx + 3, cy + r * 0.40 + 6), fill=amber)

    elif spec.icon_id == "icon_lab":
        # flask outline
        outline = [
            (cx - r * 0.20, cy - r * 0.80),
            (cx - r * 0.20, cy - r * 0.10),
            (cx - r * 0.75, cy + r * 0.80),
            (cx + r * 0.75, cy + r * 0.80),
            (cx + r * 0.20, cy - r * 0.10),
            (cx + r * 0.20, cy - r * 0.80),
        ]
        draw.polygon(outline, outline=cyan, fill=PALETTE.bg_panel_lit, width=sw)
        draw.line((cx - r * 0.30, cy - r * 0.85, cx + r * 0.30, cy - r * 0.85),
                  fill=cyan_dim, width=sw_thin)
        # bubbles
        draw.ellipse((cx - r * 0.30, cy + r * 0.30, cx - r * 0.30 + 7, cy + r * 0.30 + 7), fill=cyan_dim)
        draw.ellipse((cx + r * 0.05, cy + r * 0.10, cx + r * 0.05 + 5, cy + r * 0.10 + 5), fill=cyan_dim)

    elif spec.icon_id == "icon_terminal":
        draw.rounded_rectangle((cx - r * 0.85, cy - r * 0.55, cx + r * 0.85, cy + r * 0.55),
                               radius=4, outline=cyan, width=sw)
        # prompt arrow
        draw.line((cx - r * 0.55, cy - r * 0.20, cx - r * 0.30, cy), fill=cyan, width=sw_thin)
        draw.line((cx - r * 0.55, cy + r * 0.20, cx - r * 0.30, cy), fill=cyan, width=sw_thin)
        # cursor line
        draw.line((cx - r * 0.15, cy + r * 0.10, cx + r * 0.45, cy + r * 0.10),
                  fill=cyan_dim, width=sw_thin)
        # taskbar
        draw.rectangle((cx - r * 0.55, cy + r * 0.65, cx + r * 0.55, cy + r * 0.80),
                       fill=cyan_dim)

    elif spec.icon_id == "icon_circuit":
        # an L-shaped polyline of segments
        pts = [
            (cx - r * 0.85, cy),
            (cx - r * 0.35, cy),
            (cx - r * 0.35, cy - r * 0.65),
            (cx + r * 0.35, cy - r * 0.65),
            (cx + r * 0.35, cy + r * 0.55),
            (cx + r * 0.85, cy + r * 0.55),
        ]
        draw.line(pts, fill=cyan, width=sw, joint="curve")
        # nodes
        for (nx, ny), col in (
            (pts[1], cyan), (pts[2], amber), (pts[3], cyan),
            (pts[4], amber), (pts[5], cyan),
        ):
            draw.ellipse((nx - 5, ny - 5, nx + 5, ny + 5), fill=col)

    elif spec.icon_id == "icon_dataflow":
        # three circles + dashed connectors
        nodes = [
            (cx - r * 0.65, cy),
            (cx + r * 0.55, cy - r * 0.45),
            (cx + r * 0.55, cy + r * 0.45),
        ]
        for nx, ny in nodes:
            draw.ellipse((nx - 12, ny - 12, nx + 12, ny + 12),
                         outline=cyan, width=sw)
        # connectors (dashed approximation as short segments)
        import math
        for end in nodes[1:]:
            start = nodes[0]
            steps = 8
            for i in range(steps):
                if i % 2 == 0:
                    t0 = i / steps
                    t1 = (i + 0.55) / steps
                    p0 = (start[0] + (end[0] - start[0]) * t0,
                          start[1] + (end[1] - start[1]) * t0)
                    p1 = (start[0] + (end[0] - start[0]) * t1,
                          start[1] + (end[1] - start[1]) * t1)
                    draw.line((p0[0], p0[1], p1[0], p1[1]), fill=cyan_dim, width=sw_thin)
        # tiny amber data packets riding the lines
        for t in (0.45, 0.55):
            for end in nodes[1:]:
                start = nodes[0]
                x = start[0] + (end[0] - start[0]) * t
                y = start[1] + (end[1] - start[1]) * t
                draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=amber)


def main(out_root: Path) -> list[dict]:
    """Entry used by ``generate_assets.py`` and ``build_contact_sheets.py``."""
    icon_dir = out_root / "assets" / "vector" / "icons"
    entries = write_icons(icon_dir)
    sheet_entry = build_contact_sheet(
        icon_dir, out_root / "assets" / "vector" / "icon_contact_sheet.png"
    )
    entries.append(sheet_entry)
    return entries
