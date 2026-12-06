"""Build assets/logo.svg: the Red Connect lockup (drop mark + wordmark).

The wordmark is "Red Connect" in Familjen Grotesk 600, converted to outlines so the
SVG needs no font at runtime. The drop mark is unchanged from the original identity.

Usage (needs `pip install fonttools`):
    python scripts/build_logo.py path/to/familjen-grotesk-latin-600-normal.woff

Get the font file with: npm pack @fontsource/familjen-grotesk  (then unpack, see package/files).
"""

from __future__ import annotations

import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

TEXT = "Red Connect"
FONT_SIZE = 46.0  # px inside the 100-unit-high lockup
MARK_RIGHT = 100.0  # the drop occupies x 20..80, we leave room before the text
TEXT_X = 104.0
CENTER_Y = 51.0  # vertical centre of the drop mark
INK = "#232A35"
BLOOD = "#A81C2E"
PAD_RIGHT = 12.0


def build(font_path: Path) -> str:
    font = TTFont(str(font_path))
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    scale = FONT_SIZE / upm
    cap_h = getattr(font["OS/2"], "sCapHeight", 0) or int(upm * 0.7)
    baseline = CENTER_Y + (cap_h * scale) / 2

    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    x = TEXT_X
    for ch in TEXT:
        name = cmap[ord(ch)]
        glyph = gs[name]
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        x += glyph.width * scale
    width = round(x + PAD_RIGHT)
    d = pen.getCommands()

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 100" role="img" aria-labelledby="t">
  <title id="t">Red Connect</title>
  <!-- mark: a blood drop with a ring in it, read as "blood, right here" -->
  <path d="M50 8 C62 26 80 44 80 64 A30 30 0 0 1 20 64 C20 44 38 26 50 8 Z" fill="{BLOOD}"/>
  <circle cx="50" cy="64" r="11" fill="none" stroke="#FFFFFF" stroke-width="5"/>
  <!-- wordmark: Familjen Grotesk 600, converted to outlines so it needs no font -->
  <path d="{d}" fill="{INK}"/>
</svg>
"""


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    out = Path(__file__).resolve().parent.parent / "assets" / "logo.svg"
    out.write_text(build(Path(sys.argv[1])), encoding="utf-8")
    print(f"wrote {out}")
