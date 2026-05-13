"""Generate tileable habitat textures.

Four 256x256 textures + a 1024x256 contact sheet:
  - floor_panel_diffuse        scuffed metal floor with bevelled tile breaks
  - wall_panel_diffuse         vertical channel panels with seam shadows
  - circuit_pattern_emissive   black-and-cyan PCB trace pattern (emissive map)
  - hazard_stripe              high-contrast 45-degree warning stripe

All textures are explicitly seamless along x/y so an engine can tile them
without visible seams. The generator's noise is seeded so re-running it
produces byte-identical output.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from src.palette import PALETTE, RGB

TEX_SIZE = 256
SEED = 20260513


def _tileable_value_noise(size: int, scale: int, seed: int) -> np.ndarray:
    """Generate a tileable bilinearly-interpolated value-noise field in [0,1].

    Tileable because we sample at integer lattice points that wrap modulo
    ``scale`` and bilerp between them - so the right edge interpolates back
    to the left edge by construction.
    """
    rng = np.random.default_rng(seed)
    lattice = rng.random((scale, scale)).astype(np.float32)

    xs = np.linspace(0, scale, size, endpoint=False)
    x0 = np.floor(xs).astype(int) % scale
    x1 = (x0 + 1) % scale
    tx = xs - np.floor(xs)

    ys = np.linspace(0, scale, size, endpoint=False)
    y0 = np.floor(ys).astype(int) % scale
    y1 = (y0 + 1) % scale
    ty = ys - np.floor(ys)

    a = lattice[np.ix_(y0, x0)] * (1 - tx) + lattice[np.ix_(y0, x1)] * tx
    b = lattice[np.ix_(y1, x0)] * (1 - tx) + lattice[np.ix_(y1, x1)] * tx
    result = a * (1 - ty[:, None]) + b * ty[:, None]
    return result


def _fractal_noise(size: int, octaves: int, base_scale: int, seed: int) -> np.ndarray:
    out = np.zeros((size, size), dtype=np.float32)
    amplitude = 1.0
    total = 0.0
    for i in range(octaves):
        out += amplitude * _tileable_value_noise(size, base_scale * (2 ** i), seed + i)
        total += amplitude
        amplitude *= 0.5
    return out / total


def _hex_to_arr(hex_str: str) -> np.ndarray:
    h = hex_str.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32)


def _blend_two(t: np.ndarray, color_a: str, color_b: str) -> np.ndarray:
    a = _hex_to_arr(color_a)
    b = _hex_to_arr(color_b)
    t3 = t[..., None]
    return (a * (1 - t3) + b * t3).astype(np.uint8)


# ---------------------------------------------------------------------------
# Texture builders
# ---------------------------------------------------------------------------


def floor_panel(size: int = TEX_SIZE) -> Image.Image:
    noise = _fractal_noise(size, octaves=4, base_scale=4, seed=SEED)
    base = _blend_two(noise, PALETTE.bg_panel, PALETTE.bg_panel_lit)
    img = Image.fromarray(base, "RGB")
    draw = ImageDraw.Draw(img)

    tile = size // 4
    # bevelled grout lines + highlight
    for i in range(0, size + 1, tile):
        draw.line((i, 0, i, size), fill=PALETTE.bg_void, width=2)
        draw.line((i - 1, 0, i - 1, size), fill=PALETTE.bg_panel_lit, width=1)
        draw.line((0, i, size, i), fill=PALETTE.bg_void, width=2)
        draw.line((0, i - 1, size, i - 1), fill=PALETTE.bg_panel_lit, width=1)

    # bolt corners
    bolt = PALETTE.accent_cyan_dim
    for x in (tile // 2, tile + tile // 2, 2 * tile + tile // 2, 3 * tile + tile // 2):
        for y in (tile // 2, tile + tile // 2, 2 * tile + tile // 2, 3 * tile + tile // 2):
            # Only put bolts at every-other tile center, looks less busy
            if (x // tile + y // tile) % 2 == 0:
                draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=bolt, outline=PALETTE.ink)

    # subtle scuffs
    rng = random.Random(SEED + 1)
    for _ in range(40):
        x = rng.randrange(size)
        y = rng.randrange(size)
        L = rng.randint(4, 14)
        dx, dy = rng.choice([(1, 0), (0, 1), (1, 1)])
        draw.line((x, y, x + L * dx, y + L * dy), fill=PALETTE.surface_dim, width=1)

    return img


def wall_panel(size: int = TEX_SIZE) -> Image.Image:
    noise = _fractal_noise(size, octaves=4, base_scale=2, seed=SEED + 7)
    base = _blend_two(noise * 0.6, PALETTE.bg_panel, PALETTE.bg_panel_lit)
    img = Image.fromarray(base, "RGB")
    draw = ImageDraw.Draw(img)

    # vertical channels every 32px
    channel_w = 32
    for x in range(0, size, channel_w):
        draw.rectangle((x, 0, x + 1, size), fill=PALETTE.bg_void)
        draw.line((x + 2, 0, x + 2, size), fill=PALETTE.bg_panel_lit)
    # subtle horizontal seam at 1/3 and 2/3
    for y in (size // 3, 2 * size // 3):
        draw.line((0, y, size, y), fill=PALETTE.ink_soft, width=1)
        draw.line((0, y + 1, size, y + 1), fill=PALETTE.bg_panel_lit, width=1)

    # cyan accent stripe near top
    accent_y = 14
    draw.rectangle((0, accent_y, size, accent_y + 1), fill=PALETTE.accent_cyan_dim)

    img = img.filter(ImageFilter.SMOOTH)
    return img


def circuit_emissive(size: int = TEX_SIZE) -> Image.Image:
    img = Image.new("RGB", (size, size), PALETTE.bg_void)
    draw = ImageDraw.Draw(img)

    # A deterministic grid of right-angle PCB traces.
    rng = random.Random(SEED + 13)
    cell = 16
    cols = rows = size // cell
    nodes = set()

    def in_bounds(c: int, r: int) -> bool:
        return 0 <= c < cols and 0 <= r < rows

    # Generate ~16 random L-shaped traces; allow wrap to stay tileable.
    for _ in range(18):
        c0, r0 = rng.randrange(cols), rng.randrange(rows)
        length = rng.choice([3, 4, 5, 6, 7])
        bend_at = rng.randint(1, length - 1)
        direction = rng.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        turn = rng.choice([(0, 1), (0, -1)] if direction[0] != 0 else [(1, 0), (-1, 0)])
        cur_c, cur_r = c0, r0
        path_pts: list[tuple[int, int]] = []
        for i in range(length):
            if i == bend_at:
                dx, dy = turn
            else:
                dx, dy = direction
            cur_c = (cur_c + dx) % cols
            cur_r = (cur_r + dy) % rows
            path_pts.append((cur_c, cur_r))

        prev = (c0, r0)
        for pt in path_pts:
            p1 = (prev[0] * cell + cell // 2, prev[1] * cell + cell // 2)
            p2 = (pt[0] * cell + cell // 2, pt[1] * cell + cell // 2)
            # Only draw if non-wrapping (avoids unsightly long diagonals across
            # the texture when an L wraps around an edge).
            if abs(p1[0] - p2[0]) <= cell and abs(p1[1] - p2[1]) <= cell:
                draw.line((p1, p2), fill=PALETTE.accent_cyan, width=2)
            prev = pt
            nodes.add(pt)

    # Nodes / vias
    for (c, r) in nodes:
        x = c * cell + cell // 2
        y = r * cell + cell // 2
        draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=PALETTE.accent_cyan, outline=PALETTE.bg_void)

    # Sparse amber pads
    for _ in range(8):
        c, r = rng.randrange(cols), rng.randrange(rows)
        x = c * cell + cell // 2
        y = r * cell + cell // 2
        draw.rectangle((x - 4, y - 1, x + 4, y + 1), fill=PALETTE.accent_amber)

    # Soft bloom to make this read as emissive.
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    return img


def hazard_stripe(size: int = TEX_SIZE) -> Image.Image:
    img = Image.new("RGB", (size, size), PALETTE.ink)
    draw = ImageDraw.Draw(img)
    stripe_width = 32
    diagonal = size * 2
    # Draw stripes shifted diagonally; iterate enough times to cover the texture.
    for offset in range(-diagonal, diagonal, stripe_width * 2):
        polygon = [
            (offset, 0),
            (offset + stripe_width, 0),
            (offset + stripe_width + size, size),
            (offset + size, size),
        ]
        draw.polygon(polygon, fill=PALETTE.accent_amber)
    return img


def main(out_root: Path) -> list[dict]:
    out_dir = out_root / "assets" / "textures"
    out_dir.mkdir(parents=True, exist_ok=True)

    # ``slug`` drives the on-disk filename (kept short); manifest ``id`` is
    # prefixed with ``tex_`` so it cannot collide with a model of the same
    # shape (e.g. tex_wall_panel vs. model_wall_panel).
    builders = [
        ("floor_panel", "Floor panel", floor_panel(), "diffuse",
         "Tileable habitat floor panel - bolts, scuffs, bevelled grout."),
        ("wall_panel", "Wall panel", wall_panel(), "diffuse",
         "Tileable wall panel with vertical channels and accent stripe."),
        ("circuit_emissive", "Circuit pattern (emissive)", circuit_emissive(), "emissive",
         "Stylized PCB trace pattern, designed as an emissive map."),
        ("hazard_stripe", "Hazard stripe", hazard_stripe(), "decal",
         "Classic 45-degree warning stripe. Tile on access-restricted props."),
    ]

    entries: list[dict] = []
    images: list[tuple[str, Image.Image]] = []
    for slug, name, img, channel, desc in builders:
        path = out_dir / f"{slug}.png"
        img.save(path)
        images.append((name, img))
        entries.append({
            "id": f"tex_{slug}",
            "name": name,
            "category": "texture",
            "format": "png",
            "channel": channel,
            "path": str(path.as_posix()),
            "dimensions": [img.width, img.height],
            "tileable": True,
            "intended_use": desc,
            "source_tool": "GIMP/Krita-style raster workflow (Pillow + tileable value-noise)",
            "license": "MIT",
            "tags": ["tileable", channel],
        })

    # Contact sheet - four textures side-by-side with labels.
    pad = 16
    label_h = 30
    sheet_w = TEX_SIZE * len(images) + pad * (len(images) + 1)
    sheet_h = TEX_SIZE + label_h + pad * 2 + 40
    sheet = Image.new("RGB", (sheet_w, sheet_h), PALETTE.bg_void)
    sd = ImageDraw.Draw(sheet)
    try:
        from PIL import ImageFont
        title_font = ImageFont.truetype("seguisb.ttf", 22)
        label_font = ImageFont.truetype("segoeui.ttf", 14)
    except OSError:
        from PIL import ImageFont
        title_font = label_font = ImageFont.load_default()

    sd.text((pad, 12), "Habitat Textures - tileable, 256x256",
            fill=PALETTE.accent_cyan, font=title_font)
    for i, (name, img) in enumerate(images):
        x = pad + i * (TEX_SIZE + pad)
        sheet.paste(img, (x, 40 + pad))
        sd.text((x, 40 + pad + TEX_SIZE + 4), name,
                fill=PALETTE.surface, font=label_font)

    contact_path = out_dir / "texture_contact_sheet.png"
    sheet.save(contact_path)
    entries.append({
        "id": "texture_contact_sheet",
        "name": "Texture contact sheet",
        "category": "texture",
        "format": "png",
        "path": str(contact_path.as_posix()),
        "dimensions": [sheet_w, sheet_h],
        "intended_use": "README / portfolio preview",
        "source_tool": "PIL composite",
        "license": "MIT",
        "tags": ["contact-sheet"],
    })

    return entries
