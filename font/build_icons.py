"""Build the two demo wordmarks from Simple Icons Fit, at cap height and full em height."""

from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

root = Path(__file__).resolve().parents[1]
# Menlo Regular, measured from H. No Menlo outlines are embedded.
em, cap, ascent, descent = 2048, 1493, 1901, -483


def build(grid=False):
    family = "Simple Icons Grid" if grid else "Simple Icons Caps"
    ps = family.replace(" ", "") + "-Regular"
    height = em if grid else cap
    asc, desc = (em, 0) if grid else (ascent, descent)
    source = TTFont(root / "Resources/SimpleIcons-Fit.otf")
    outlines = source.getGlyphSet()
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (em, 0)}
    cmap = {0xEA76: "amd", 0xEA7A: "amg"}
    for cp, name in cmap.items():
        original = source.getBestCmap()[cp]
        if original != name:
            raise ValueError(f"Unexpected glyph {original} at U+{cp:04X}")
        bounds = BoundsPen(outlines)
        outlines[original].draw(bounds)
        left, bottom, right, top = bounds.bounds
        scale = height / (top - bottom)
        pen = TTGlyphPen(None)
        transform = (scale, 0, 0, scale, -scale * left, -scale * bottom)
        outlines[original].draw(TransformPen(pen, transform))
        glyphs[name] = pen.glyph()
        metrics[name] = (round((right - left) * scale), 0)

    fb = FontBuilder(em, isTTF=True)
    fb.font["head"].fontRevision = 1.1
    fb.setupGlyphOrder(list(glyphs))
    if grid:
        # Two aliases per outline allow center and fill to share one font.
        cmap = {0xE120 + i: name for i, name in enumerate(tuple(cmap.values()) * 2)}
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=asc, descent=desc)
    fb.setupNameTable(
        {
            "familyName": family,
            "styleName": "Regular",
            "fullName": family + " Regular",
            "psName": ps,
            "version": "Version 1.100",
            "uniqueFontIdentifier": ps + "-1.1",
            "copyright": source["name"].getDebugName(0),
            "description": "Font-Aware Cell Widths for Terminals uses this unofficial two-glyph subset of Simple Icons Fit 16.41.0.",
            "vendorURL": "https://github.com/simple-icons/simple-icons-font",
        }
    )
    fb.setupOS2(
        sTypoAscender=asc,
        sTypoDescender=desc,
        usWinAscent=asc,
        usWinDescent=-desc,
        sCapHeight=height,
        sxHeight=1120,
    )
    fb.setupPost()
    fb.setupMaxp()
    fb.font.recalcTimestamp = False
    fb.font["head"].created = fb.font["head"].modified = 3859747200
    fb.save(root / "font" / f"{ps}.ttf")


if __name__ == "__main__":
    build()
    build(grid=True)
