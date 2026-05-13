"""Shared palette and design tokens for the AI Research Asset Lab.

Every generator imports from here so the icons, pixel art, textures, 3D
material colors, and concept board stay visually coherent. Hex values are
chosen to feel like a research-vessel UI - cyan accents on a deep navy base
with warm amber utility highlights and a single magenta hazard pop.
"""

from __future__ import annotations

from typing import NamedTuple


def hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    hex_str = hex_str.lstrip("#")
    return (int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16))


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#%02x%02x%02x" % rgb


class Palette(NamedTuple):
    """All design tokens used across the asset pack."""

    # surfaces (darkest -> lightest)
    bg_void: str = "#06080f"
    bg_deep: str = "#0d1426"
    bg_panel: str = "#162038"
    bg_panel_lit: str = "#23304c"
    surface: str = "#cdd7e6"
    surface_dim: str = "#8893aa"

    # ink / outline
    ink: str = "#070b16"
    ink_soft: str = "#1d2740"

    # accents
    accent_cyan: str = "#54e3ff"
    accent_cyan_dim: str = "#2992b8"
    accent_amber: str = "#f4b942"
    accent_amber_dim: str = "#a67a1f"

    # state
    hazard_magenta: str = "#ff4da6"
    status_green: str = "#6ee7b7"
    status_red: str = "#ff6b6b"

    # data / hologram
    data_violet: str = "#a78bfa"


PALETTE = Palette()


# Convenience exports as RGB tuples for PIL.
RGB = {name: hex_to_rgb(value) for name, value in PALETTE._asdict().items()}


# A short readable name for the project (used by manifest + README).
PROJECT_NAME = "AI Research Asset Lab"
THEME_NAME = "Modular AI Research Habitat"
SHORT_DESCRIPTION = (
    "A cohesive 2D + 3D asset pack for a fictional AI research habitat: vector "
    "iconography, a pixel-art maintenance drone, tileable PBR-ready textures, "
    "modular .obj props, and a Three.js viewer."
)
