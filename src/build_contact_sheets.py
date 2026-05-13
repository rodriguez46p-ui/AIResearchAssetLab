"""Rebuild *only* the contact sheets (icons, textures) without regenerating
the underlying assets. Useful when iterating on layout/typography without
re-rasterizing every texture.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.generators import icons, textures  # noqa: E402


def main() -> int:
    print("Rebuilding icon contact sheet...")
    icons.build_contact_sheet(
        ROOT / "assets" / "vector" / "icons",
        ROOT / "assets" / "vector" / "icon_contact_sheet.png",
    )
    print("Rebuilding texture contact sheet...")
    # The texture builder produces the contact sheet as a side effect of
    # generation; we re-run the full builder here for simplicity.
    textures.main(ROOT)
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
