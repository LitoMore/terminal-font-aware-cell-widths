"""Build five full-em prompt symbols from Font Awesome 4.7.0 (SIL OFL 1.1)."""

import hashlib
from pathlib import Path

from font_metadata import OFL_NAMES
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
EM = 2048
SOURCE = HERE.parent / "build/fontawesome-webfont.ttf"
DIGEST = "aa58f33f239a0fb02f5c7a6c45c043d7a9ac9a093335806694ecd6d4edc0d6a8"


def build():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Expected the Font Awesome 4.7.0 webfont")
    source = TTFont(SOURCE)
    outlines = source.getGlyphSet()
    cmap = {
        cp: source.getBestCmap()[cp] for cp in (0xF07C, 0xF113, 0xF126, 0xF252, 0xF017)
    }
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (EM, 0)}
    for name in cmap.values():
        bounds = BoundsPen(outlines)
        outlines[name].draw(bounds)
        left, bottom, right, top = bounds.bounds
        s = EM / (top - bottom)
        pen = TTGlyphPen(None)
        outlines[name].draw(TransformPen(pen, (s, 0, 0, s, -left * s, -bottom * s)))
        glyphs[name] = pen.glyph()
        metrics[name] = (round((right - left) * s), 0)

    fb = FontBuilder(EM, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=EM, descent=0)
    fb.setupNameTable(
        {
            **OFL_NAMES,
            "copyright": source["name"].getDebugName(0),
            "description": "Five Font Awesome 4.7.0 symbols scaled to one em in height.",
            "familyName": "Prompt Symbols",
            "styleName": "Regular",
            "fullName": "Prompt Symbols Regular",
            "psName": "PromptSymbols-Regular",
        }
    )
    fb.setupOS2(sTypoAscender=EM, sTypoDescender=0, usWinAscent=EM, usWinDescent=0)
    fb.setupPost()
    fb.font.recalcTimestamp = False
    fb.font["head"].created = fb.font["head"].modified = 3859747200
    fb.save(HERE / "PromptSymbols-Regular.ttf")


if __name__ == "__main__":
    build()
