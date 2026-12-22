"""Build Ornament Mono from original outlines. Run with fontTools installed."""

from math import cos, hypot, pi, sin
from pathlib import Path

from font_metadata import OFL_NAMES
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen


class Ornament:
    """Horizontal coordinates start at the left tip. The optical axis is y=0."""

    def __init__(self, width):
        self.axis = 305
        self.w = width
        self.c = width // 2
        self.pen = TTGlyphPen(None)

    def polygon(self, points, hole=False):
        # Clockwise for solids, counterclockwise for counters.
        pts = [(round(x), round(y + self.axis)) for x, y in points]
        area = sum(x * v - y * u for (x, y), (u, v) in zip(pts, pts[1:] + pts[:1]))
        if (area > 0) != hole:
            pts.reverse()
        self.pen.moveTo(pts[0])
        for pt in pts[1:]:
            self.pen.lineTo(pt)
        self.pen.closePath()

    def line(self, a, b, weight=56):
        x, y = a
        u, v = b
        r = weight / (2 * hypot(u - x, v - y))
        dx, dy = (v - y) * r, (x - u) * r
        self.polygon(
            [(x + dx, y + dy), (u + dx, v + dy), (u - dx, v - dy), (x - dx, y - dy)]
        )

    def circle(self, x, y, radius, hole=False):
        self.polygon(
            [
                (x + radius * cos(i * pi / 24), y + radius * sin(i * pi / 24))
                for i in range(48)
            ],
            hole,
        )

    def diamond(self, x, rx, ry, hole=False):
        self.polygon([(x - rx, 0), (x, ry), (x + rx, 0), (x, -ry)], hole)

    def star(self, x, rx, ry):
        for sx in (-1, 1):
            for sy in (-1, 1):
                # A quadratic cusp with a shallow shoulder.
                self.polygon(
                    [(x, 0)]
                    + [
                        (x + sx * rx * (1 - t) ** 2, sy * ry * t * t)
                        for t in (i / 16 for i in range(17))
                    ]
                )

    def pair(self, start, end, y=0, weight=54):
        self.line((start, y), (end, y), weight)
        self.line((self.w - start, y), (self.w - end, y), weight)


def ornaments():
    g = Ornament(2140)
    g.diamond(g.c, 430, 306)
    g.diamond(g.c, 263, 181, True)
    g.diamond(g.c, 93, 71)
    for x in (240, g.w - 240):
        g.diamond(x, 240, 81)
    yield "facet", g

    g = Ornament(3790)
    g.pair(0, g.c - 545)
    g.star(g.c, 510, 435)
    for x in (g.c - 770, g.c + 770):
        g.star(x, 207, 215)
    yield "polaris", g

    g = Ornament(6470)
    g.pair(0, g.c - 830)
    for x in (g.c - 550, g.c, g.c + 550):
        g.diamond(x, 310, 246)
        g.diamond(x, 203, 158, True)
    yield "lattice", g

    g = Ornament(8920)
    g.pair(0, g.c - 1430)
    for sign in (-1, 1):
        for d, r in ((1160, 73), (773, 136)):
            x = g.c + sign * d
            g.circle(x, 0, r)
            if r > 100:
                g.circle(x, 0, r - 50, True)
    g.circle(g.c, 0, 301)
    g.circle(g.c, 0, 231, True)
    g.line((g.c - 523, -150), (g.c + 523, 150), 67)
    yield "orbit", g

    g = Ornament(11370)
    for sign in (-1, 1):
        g.line((g.c + sign * 290, 0), (g.c + sign * (g.c - 85), 0), 44)
        g.circle(g.c + sign * (g.c - 85), 0, 85)
        for i in range(6):
            x, length = g.c + sign * (425 + i * 435), 440 - i * 26
            for side in (-1, 1):
                g.polygon(
                    [
                        (x, side * 24),
                        (x + sign * length * 0.45, side * (270 - i * 23)),
                        (x + sign * length, side * (400 - i * 35)),
                        (x + sign * length * 0.68, side * (156 - i * 14)),
                    ]
                )
    g.diamond(g.c, 201, 320)
    yield "laurel", g

    g = Ornament(14260)
    g.pair(0, g.c - 2270, 0, 53)
    for i in range(-12, 13):
        x = g.c + i * 174
        h = 40 + (365 - abs(i) * 26) * (0.55 + 0.45 * cos(1.65 * i))
        g.line((x, -h), (x, h), 88)
    yield "pulse", g

    g = Ornament(17340)
    g.pair(0, g.c - 2550)
    for i in (1, -1):
        for j in (1, -1):
            x = g.c + i * 2170
            g.line((x, j * 105), (g.c + i * (g.c - 620), j * 105), 43)
            g.line((x, j * 105), (x - i * 232, j * 321), 52)
            g.line((x - i * 232, j * 321), (g.c + i * 880, j * 321), 52)
        g.diamond(g.c + i * 1510, 404, 127)
    g.star(g.c, 880, 413)
    yield "marquee", g

    g = Ornament(21180)
    # Two interleaved sine waves with pauses at the ends.
    g.pair(0, 1360)
    for sign in (-1, 1):
        wave = [
            (1360 + (g.w - 2720) * i / 480, sign * 205 * sin(i * pi / 40))
            for i in range(481)
        ]
        g.polygon(
            [(x, y + 28) for x, y in wave] + [(x, y - 28) for x, y in reversed(wave)]
        )
    for i in range(12):
        g.circle(1360 + (g.w - 2720) * (i + 0.5) / 12, 0, 72)
    yield "braid", g

    g = Ornament(28350)
    for i in (-1, 1):
        g.line((g.c + i * 592, 0), (g.c + i * (g.c - 290), 0), 51)
        for d in (0, 440, 880):
            g.star(g.c + i * (g.c - 305 - d), 305, 314 - d * 0.19)
        for d in (1460, 2620, 3310, 4000):
            g.diamond(g.c + i * d, 232, 175)
        for j in (-1, 1):
            g.line((g.c + i * 4650, j * 122), (g.c + i * (g.c - 1740), j * 122), 39)
    g.star(g.c, 683, 441)
    yield "horizon", g


def tiles():
    """Three rows of an Art Deco frame. The same rails meet at both line edges."""
    for name, side in (("crown", 1), ("rosette", 0), ("base", -1)):
        g = Ornament(8700)
        g.axis = 300  # y = -500 .. +500 maps exactly onto descent .. ascent.
        c = g.c
        for x, w in ((44, 88), (212, 35)):
            for rail in (x, g.w - x):
                stop = (290 if x == 44 else 128) if side else 500
                sign = side or 1
                g.line((rail, -sign * 500), (rail, sign * stop), w)
        if side:

            def segment(x, y, u, v, width, g=g, c=c, side=side):
                for sign in (-1, 1):
                    g.line((c + sign * x, side * y), (c + sign * u, side * v), width)

            segment(4350 - 44, 262, 4080, 262, 56)
            segment(4080, 262, 4080, 394, 56)
            segment(4108, 368, 1320, 368, 52)
            segment(1320, 368, 1080, 128, 52)
            segment(1080, 128, 630, 128, 52)
            segment(4156, 108, 3870, 108, 40)
            segment(3870, 108, 3870, 218, 40)
            segment(3890, 198, 1440, 198, 40)
            segment(1440, 198, 1200, -42, 40)
            segment(1200, -42, 630, -42, 40)
            for sign in (-1, 1):
                g.circle(c + sign * 1610, -side * 84, 61)
                g.circle(c + sign * 1820, -side * 84, 36)
                for i in range(3):
                    x = c + sign * (3290 + i * 195)
                    g.polygon(
                        [
                            (x - 156, -side * 35),
                            (x + 58, -side * 35),
                            (x + 288, -side * 265),
                            (x + 74, -side * 265),
                        ]
                    )
            g.diamond(c, 660, 380)
            g.diamond(c, 532, 298, True)
            g.star(c, 410, 246)
        else:
            for sign in (-1, 1):
                for offset in (0, 268):
                    g.diamond(c + sign * (g.c - 570 - offset), 145, 282)
                for offset in (1180, 2590):
                    g.star(c + sign * offset, 255, 245)
                g.circle(c + sign * 3050, 0, 74)
                g.circle(c + sign * 3360, 0, 40)
            g.pair(2050, c - 1520, weight=49)
            g.pair(2050, c - 1520, 123, 28)
            g.pair(2050, c - 1520, -123, 28)
            for i in range(16):
                a = i * pi / 8
                g.line(
                    (c + 456 * cos(a), 310 * sin(a)),
                    (c + 840 * cos(a), 440 * sin(a)),
                    40,
                )
            g.circle(c, 0, 252)
            g.circle(c, 0, 197, True)
            g.star(c, 165, 165)
        yield name, g


def build():
    fb = FontBuilder(1000, isTTF=True)
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (600, 0)}
    cmap = {}
    for cp, (name, ornament) in enumerate(ornaments(), 0xE100):
        glyphs[name] = ornament.pen.glyph()
        metrics[name] = (ornament.w, 0)
        cmap[cp] = name
        print(f"U+{cp:04X} {name:10} {ornament.w / 1000:.2f} em")
    # Aliases allow side-by-side rendering of identical contours in three modes.
    for i, (name, tile) in enumerate(tiles()):
        glyphs[name] = tile.pen.glyph()
        metrics[name] = (tile.w, 0)
        for base in (0xE110, 0xE113, 0xE116):
            cmap[base + i] = name
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable(
        {
            **OFL_NAMES,
            "familyName": "Ornament Mono",
            "styleName": "Regular",
            "fullName": "Ornament Mono Regular",
            "psName": "OrnamentMono-Regular",
            "version": "Version 1.100",
            "uniqueFontIdentifier": "OrnamentMono-Regular-1.1",
        }
    )
    fb.setupOS2(
        sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200
    )
    fb.setupPost()
    fb.setupMaxp()
    fb.font.recalcTimestamp = False
    fb.font["head"].created = fb.font["head"].modified = 3859747200
    fb.save(Path(__file__).with_name("OrnamentMono-Regular.ttf"))


if __name__ == "__main__":
    build()
