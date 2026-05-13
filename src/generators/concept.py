"""Composite the hero concept board from rendered assets.

Reads the previously generated render PNGs, icon contact sheet, texture
contact sheet, and pixel-drone sprite sheet, then arranges them on a
single annotated board that doubles as the "Krita-style scene mockup"
deliverable.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from src.palette import PALETTE


W, H = 1600, 1000


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        name = "seguisb.ttf" if bold else "segoeui.ttf"
        return ImageFont.truetype(name, size)
    except OSError:
        return ImageFont.load_default()


def _gradient_bg() -> Image.Image:
    img = Image.new("RGB", (W, H))
    px = img.load()
    import math
    for y in range(H):
        t = y / (H - 1)
        r = int((1 - t) * 0x12 + t * 0x05)
        g = int((1 - t) * 0x20 + t * 0x08)
        b = int((1 - t) * 0x35 + t * 0x12)
        for x in range(W):
            # subtle vignette
            cx, cy = W / 2, H / 2
            v = math.hypot((x - cx) / cx, (y - cy) / cy)
            falloff = max(0.0, 1.0 - v * 0.35)
            px[x, y] = (int(r * falloff), int(g * falloff), int(b * falloff))
    return img


def _label_card(draw: ImageDraw.ImageDraw, x: int, y: int, title: str, body: str) -> None:
    pad = 10
    title_font = _font(14, bold=True)
    body_font = _font(12)
    body_w = 280
    # Box
    bbox = draw.textbbox((0, 0), body, font=body_font)
    body_h = bbox[3] - bbox[1]
    box_h = 30 + body_h + pad
    draw.rectangle((x, y, x + body_w + pad * 2, y + box_h), fill=(8, 12, 24), outline=PALETTE.accent_cyan_dim)
    draw.rectangle((x, y, x + 6, y + box_h), fill=PALETTE.accent_cyan)
    draw.text((x + pad + 10, y + 6), title, fill=PALETTE.accent_cyan, font=title_font)
    draw.text((x + pad + 10, y + 26), body, fill=PALETTE.surface, font=body_font)


def _paste_with_caption(canvas: Image.Image, img: Image.Image, x: int, y: int,
                        caption: str, *, max_w: int) -> None:
    # Scale to fit max_w.
    scale = max_w / img.width
    new_size = (int(img.width * scale), int(img.height * scale))
    fitted = img.resize(new_size, Image.LANCZOS)
    # Outer frame
    pad = 8
    draw = ImageDraw.Draw(canvas)
    frame_box = (x - pad, y - pad, x + new_size[0] + pad, y + new_size[1] + pad + 26)
    draw.rectangle(frame_box, fill=(12, 16, 30), outline=PALETTE.accent_cyan_dim)
    canvas.paste(fitted, (x, y))
    draw.text((x, y + new_size[1] + 4), caption, fill=PALETTE.surface, font=_font(13, bold=True))


def build_concept_board(out_root: Path) -> dict:
    img = _gradient_bg()
    draw = ImageDraw.Draw(img)

    # Title block
    draw.text((48, 36), "AI RESEARCH HABITAT", fill=PALETTE.accent_cyan, font=_font(42, bold=True))
    draw.text(
        (48, 92),
        "Modular asset pack - 2D iconography, pixel character, tileable surfaces, low-poly props.",
        fill=PALETTE.surface, font=_font(18),
    )
    draw.line((48, 130, W - 48, 130), fill=PALETTE.accent_cyan_dim, width=1)

    renders_dir = out_root / "assets" / "renders"
    vector_dir = out_root / "assets" / "vector"
    pixel_dir = out_root / "assets" / "pixel"
    texture_dir = out_root / "assets" / "textures"

    # Hero render row (AI core left, drone center, crate right)
    hero_size = 420
    hero_y = 160
    ai_path = renders_dir / "render_ai_core.png"
    drone_path = renders_dir / "render_drone.png"
    crate_path = renders_dir / "render_crate.png"

    if ai_path.exists():
        _paste_with_caption(img, Image.open(ai_path).convert("RGB"),
                            48, hero_y, "AI core console", max_w=hero_size)
    if drone_path.exists():
        _paste_with_caption(img, Image.open(drone_path).convert("RGB"),
                            48 + hero_size + 60, hero_y, "Maintenance drone", max_w=hero_size)
    if crate_path.exists():
        _paste_with_caption(img, Image.open(crate_path).convert("RGB"),
                            48 + (hero_size + 60) * 2, hero_y, "Equipment crate", max_w=hero_size)

    # Bottom row: icons, drone sprite sheet, textures
    bottom_y = 650

    # Icons
    icon_sheet = vector_dir / "icon_contact_sheet.png"
    if icon_sheet.exists():
        sheet = Image.open(icon_sheet).convert("RGB")
        _paste_with_caption(img, sheet, 48, bottom_y, "Iconography (12 SVGs)", max_w=580)

    # Pixel sprite sheet - upscale 4x for readability.
    sprite_path = pixel_dir / "drone_spritesheet.png"
    if sprite_path.exists():
        sprite = Image.open(sprite_path).convert("RGBA")
        upscaled = sprite.resize(
            (sprite.width * 4, sprite.height * 4), Image.NEAREST
        )
        # Composite onto a dark backdrop for the caption frame.
        backdrop = Image.new("RGB", upscaled.size, PALETTE.bg_panel)
        backdrop.paste(upscaled, (0, 0), upscaled)
        _paste_with_caption(img, backdrop, 660, bottom_y,
                            "Drone sprite sheet (8 frames)", max_w=560)

    # Texture contact sheet
    tex_sheet = texture_dir / "texture_contact_sheet.png"
    if tex_sheet.exists():
        sheet = Image.open(tex_sheet).convert("RGB")
        _paste_with_caption(img, sheet, 1240, bottom_y,
                            "Tileable textures", max_w=310)

    # Side annotations
    _label_card(draw, W - 350, 170,
                "Theme", "Cyan + amber on deep navy. Modular research lab readability.")
    _label_card(draw, W - 350, 260,
                "Tooling", "GIMP, Inkscape, Krita, Aseprite, Blender, Godot pipeline.")
    _label_card(draw, W - 350, 350,
                "Reproducible", "Every asset is regenerated by src/generate_assets.py.")
    _label_card(draw, W - 350, 440,
                "License", "MIT - all assets original to this repo.")

    # Footer bar
    draw.line((48, H - 60, W - 48, H - 60), fill=PALETTE.accent_cyan_dim, width=1)
    draw.text((48, H - 46), "AI RESEARCH ASSET LAB - portfolio sample",
              fill=PALETTE.surface_dim, font=_font(13, bold=True))
    draw.text((W - 220, H - 46), "github.com/.../AIResearchAssetLab",
              fill=PALETTE.surface_dim, font=_font(13))

    # Soft bloom on the cyan accents (cheap: blur a copy and screen-blend).
    bloom = img.filter(ImageFilter.GaussianBlur(radius=2))
    img = Image.blend(img, bloom, 0.18)

    out_dir = out_root / "assets" / "concept"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "01_habitat_concept.png"
    img.save(out_path)

    return {
        "id": "habitat_concept",
        "name": "Habitat concept board",
        "category": "concept",
        "format": "png",
        "path": str(out_path.as_posix()),
        "dimensions": [W, H],
        "intended_use": "Portfolio hero image / pitch deck cover",
        "source_tool": "Krita-style concept board (PIL composite of generated assets)",
        "license": "MIT",
        "tags": ["concept", "hero"],
    }


def main(out_root: Path) -> list[dict]:
    return [build_concept_board(out_root)]
