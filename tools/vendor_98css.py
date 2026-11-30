"""Vendor 98.css (https://github.com/jdan/98.css) into worker/public/vendor/98/.

The pages use 98.css for their Windows 98 look. It is self-hosted, so there are no
third-party requests, and built here instead of with 98.css's Node build:

* `svg-load("./icon/x.svg")` → inline `data:` URLs (what postcss-inline-svg does);
  CSS variables and calc() are left for the browser.
* The pixel fonts ("MS Sans Serif" FontStruction by "lou", CC BY-SA 3.0) only cover
  ASCII. This adds what the German pages need, drawn in the same 1 px grid:
  ä ö ü Ä Ö Ü, « », → and ✓, and gives the bold cut the punctuation it lacks
  (. , ? / …), emboldened from the regular one.

    git clone --depth 1 https://github.com/jdan/98.css /tmp/98
    python -m tools.vendor_98css /tmp/98

Needs fontTools (dev only).
"""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import urllib.parse

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

OUT = pathlib.Path(__file__).resolve().parent.parent / "worker" / "public" / "vendor" / "98"
FONTS = {
    "ms_sans_serif": "fonts/src/ms-sans-serif/MS Sans Serif.ttf",
    "ms_sans_serif_bold": "fonts/src/ms-sans-serif-bold/MS Sans Serif Bold.ttf",
}


def build_css(src: pathlib.Path) -> str:
    css = (src / "style.css").read_text(encoding="utf-8")

    def inline(m: re.Match) -> str:
        svg = (src / m.group(1)).read_text(encoding="utf-8")
        svg = re.sub(r">\s+<", "><", svg.strip())
        return 'url("data:image/svg+xml,' + urllib.parse.quote(svg, safe=" /:=';,") + '")'

    css = re.sub(r'svg-load\("([^"]+)"\)', inline, css)
    # One woff source per face (the woff2 line overrode it; we only ship woff).
    css = re.sub(r'\s*src: url\("fonts/converted/[^"]+\.woff2"\) format\("woff2"\);', "", css)
    css = css.replace('url("fonts/converted/', 'url("fonts/')
    if "svg-load" in css:
        raise SystemExit("unhandled svg-load()")
    return css


# ---- Fonts --------------------------------------------------------------------------
def _pixels(rows: list[str]) -> list[tuple[int, int]]:
    """Pixel art, top row first, '#' = on; returns (column, row-from-baseline)."""
    height = len(rows)
    return [(x, height - 1 - y) for y, line in enumerate(rows) for x, c in enumerate(line) if c == "#"]


EXTRA = {
    # (pixels, lowest row, advance in pixels)
    "guillemotleft": (_pixels([".#.#", "#.#.", ".#.#"]), 1, 5),
    "guillemotright": (_pixels(["#.#.", ".#.#", "#.#."]), 1, 5),
    "arrowright": (_pixels(["...#.", "#####", "...#."]), 2, 6),
    "checkmark": (_pixels(["....#", "...#.", "#.#..", ".#..."]), 1, 6),
}
UMLAUTS = {"adieresis": "a", "odieresis": "o", "udieresis": "u",
           "Adieresis": "A", "Odieresis": "O", "Udieresis": "U"}
CODEPOINTS = {"adieresis": 0xE4, "odieresis": 0xF6, "udieresis": 0xFC, "Adieresis": 0xC4,
              "Odieresis": 0xD6, "Udieresis": 0xDC, "guillemotleft": 0xAB, "guillemotright": 0xBB,
              "arrowright": 0x2192, "checkmark": 0x2713}


def _add_glyph(font: TTFont, name: str, glyph, advance: int, codepoint: int) -> None:
    font.getGlyphOrder().append(name)
    font["glyf"].glyphs[name] = glyph
    font["glyf"].glyphOrder = font.getGlyphOrder()
    font["hmtx"].metrics[name] = (advance, 0)
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap[codepoint] = name


def _square(pen, x: int, y: int, px: float, w: int = 1) -> None:
    pen.moveTo((x * px, y * px))
    pen.lineTo((x * px, (y + 1) * px))
    pen.lineTo(((x + w) * px, (y + 1) * px))
    pen.lineTo(((x + w) * px, y * px))
    pen.closePath()


def patch_font(path: pathlib.Path, regular: TTFont | None) -> TTFont:
    font = TTFont(path)
    px = font["head"].unitsPerEm / 11  # the fonts are an 11 px grid
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    bold = regular is not None

    # Punctuation the bold cut lacks: borrow it from the regular cut.
    if bold:
        reg_cmap, reg_glyphs = regular.getBestCmap(), regular.getGlyphSet()
        for cp in range(0x20, 0x7F):
            if cp in cmap or cp not in reg_cmap:
                continue
            src = reg_cmap[cp]
            pen = TTGlyphPen(None)
            reg_glyphs[src].draw(pen)
            reg_glyphs[src].draw(TransformPen(pen, (1, 0, 0, 1, px, 0)))  # 2 px strokes, like bold
            _add_glyph(font, f"{src}.reg", pen.glyph(), regular["hmtx"][src][0] + round(px), cp)
        glyphs, cmap = font.getGlyphSet(), font.getBestCmap()

    for name, base in UMLAUTS.items():
        bname = cmap[ord(base)]
        bounds = BoundsPen(glyphs)
        glyphs[bname].draw(bounds)
        width = round(bounds.bounds[2] / px)
        pen = TTGlyphPen(glyphs)
        glyphs[bname].draw(pen)
        dot = 2 if bold else 1
        row = 8 if base.islower() else 10  # like the dot on i; above the caps
        _square(pen, 1 if not bold else 0, row, px, dot)
        _square(pen, width - 1 - dot if not bold else width - dot, row, px, dot)
        _add_glyph(font, name, pen.glyph(), font["hmtx"][bname][0], CODEPOINTS[name])

    for name, (pixels, low, advance) in EXTRA.items():
        pen = TTGlyphPen(None)
        for x, y in pixels:
            if bold:
                _square(pen, x, y + low, px, 2)
            else:
                _square(pen, x, y + low, px)
        _add_glyph(font, name, pen.glyph(), round((advance + (1 if bold else 0)) * px), CODEPOINTS[name])
    return font


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src", type=pathlib.Path, help="a checkout of github.com/jdan/98.css")
    args = ap.parse_args(argv)
    (OUT / "fonts").mkdir(parents=True, exist_ok=True)
    (OUT / "98.css").write_text(build_css(args.src), encoding="utf-8")
    regular = patch_font(args.src / FONTS["ms_sans_serif"], None)
    bold = patch_font(args.src / FONTS["ms_sans_serif_bold"], TTFont(args.src / FONTS["ms_sans_serif"]))
    for name, font in (("ms_sans_serif", regular), ("ms_sans_serif_bold", bold)):
        font.flavor = "woff"
        font.save(OUT / "fonts" / f"{name}.woff")
    shutil.copy(args.src / "LICENSE", OUT / "LICENSE")
    shutil.copy(args.src / "fonts/src/ms-sans-serif/license.txt", OUT / "fonts" / "LICENSE.txt")
    print(f"wrote {OUT.relative_to(OUT.parents[3])}")


if __name__ == "__main__":
    main()
