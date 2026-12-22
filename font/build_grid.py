"""Draw Ornament Grid, a set of joinable symbols on a 1:2 terminal grid."""

from math import cos, hypot, pi, sin
from pathlib import Path

from engraving import add_art
from font_metadata import OFL_NAMES
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from neon import add_neon
from starfall import build_starfall

ROOT = Path(__file__).resolve().parents[1]
tiles = {}


class Tile:
    """One terminal row, 16 by 32 drawing units per cell, y pointing down."""

    def __init__(self, name, cells, *, register=True):
        if name in tiles or not 1 <= cells <= 64:
            raise ValueError(name)
        self.w = cells * 16
        self.pen = TTGlyphPen(None)
        if register:
            tiles[name] = self

    def shape(self, pts, hole=False):
        # TrueType contours use signed 16-bit coordinates. Keep the full
        # 32768-unit advance on 64-cell rows and round the right tip inward.
        pts = [(min(32767, round(x * 32)), round((24 - y) * 32)) for x, y in pts]
        area = sum(x * b - a * y for (x, y), (a, b) in zip(pts, pts[1:] + pts[:1]))
        if (area > 0) != hole:
            pts.reverse()
        self.pen.moveTo(pts[0])
        for pt in pts[1:]:
            self.pen.lineTo(pt)
        self.pen.closePath()

    def box(self, x, y, u, v, hole=False):
        self.shape([(x, y), (x, v), (u, v), (u, y)], hole)

    def stroke(self, x, y, u, v, weight=2):
        r = weight / (2 * hypot(u - x, v - y))
        a, b = (v - y) * r, (x - u) * r
        self.shape([(x + a, y + b), (x - a, y - b), (u - a, v - b), (u + a, v + b)])

    def disc(self, x, y, r, hole=False):
        self.shape(
            [(x + r * cos(i * pi / 24), y + r * sin(i * pi / 24)) for i in range(48)],
            hole,
        )

    def gem(self, x, y, r, h=None, hole=False):
        h = h or r
        self.shape([(x - r, y), (x, y - h), (x + r, y), (x, y + h)], hole)

    def flare(self, x, y, r, h):
        self.shape(
            [
                (x - r, y),
                (x - r * 0.23, y - h * 0.21),
                (x, y - h),
                (x + r * 0.23, y - h * 0.21),
                (x + r, y),
                (x + r * 0.23, y + h * 0.21),
                (x, y + h),
                (x - r * 0.23, y + h * 0.21),
            ]
        )


def borders():
    for size in (1, 2, 4, 8, 16, 32):
        # One weight for table rules, one for illuminated scrollwork.
        t = Tile(f"rule{size}", size)
        t.box(0, 15, t.w, 17)
        t = Tile(f"vine{size}", size)
        t.box(0, 15, t.w, 17)
        for n in range(size // 2):
            x = 16 + n * 32
            for sign in (-1, 1):
                t.shape(
                    [
                        (x - 14, 16),
                        (x - 5, 16 + sign * 7),
                        (x + 5, 16 + sign * 7),
                        (x + 14, 16),
                        (x + 4, 16 + sign * 4),
                        (x - 4, 16 + sign * 4),
                    ]
                )
            t.gem(x, 16, 4, 3)
        t = Tile(f"wire{size}", size)
        t.box(0, 14, t.w, 15.5)
        t.box(0, 17, t.w, 18.5)
        for x in range(12, t.w - 6, 32):
            t.shape([(x - 6, 21), (x, 11), (x + 5, 11), (x - 1, 21)])
    for n in (1, 2):
        t = Tile(f"jewel{n}", n)
        t.gem(t.w / 2, 16, t.w / 2, 14)
        t.gem(t.w / 2, 16, t.w * 0.35, 10, True)
        t.flare(t.w / 2, 16, t.w * 0.28, 8)
    for name, sides in {
        "nw": "rd",
        "ne": "ld",
        "sw": "ru",
        "se": "lu",
        "west": "rud",
        "east": "lud",
        "tee": "lrd",
        "base": "lru",
        "cross": "lrud",
        "post": "ud",
    }.items():
        t = Tile(name, 1)
        # A small rivet gives even vertical tiles a full cell of ink.
        if name == "post":
            t.box(7, 0, 9, 32)
            t.gem(8, 16, 8, 3)
        else:
            if "l" in sides:
                t.box(0, 15, 8, 17)
            if "r" in sides:
                t.box(8, 15, 16, 17)
            if "u" in sides:
                t.box(7, 0, 9, 16)
            if "d" in sides:
                t.box(7, 16, 9, 32)
            t.gem(8, 16, 8, 8)
            t.gem(8, 16, 4, 4, True)
    for n in range(3, 11):
        t = Tile(f"jewel{n}", n)
        c = t.w / 2
        t.box(0, 15, c - 15, 17)
        t.box(c + 15, 15, t.w, 17)
        t.gem(c, 16, 19, 15)
        t.gem(c, 16, 15, 12, True)
        t.flare(c, 16, 11, 9)
        for sign in (-1, 1):
            if n < 4:
                continue
            for y in (-1, 1):
                t.shape(
                    [
                        (c + sign * 14, 16),
                        (c + sign * 25, 16 + 8 * y),
                        (c + sign * (c - 3), 16),
                        (c + sign * 25, 16 + 4 * y),
                    ]
                )
            if n > 5:
                t.disc(c + sign * 27, 16, 3)
    for side in ("left", "right"):
        t = Tile(side, 1)
        t.flare(8, 16, 8, 11)
        for corner in ("top", "bottom"):
            t = Tile(f"{side}-{corner}", 1)
            y = 32 if corner == "top" else 0
            x = 16 if side == "left" else 0
            t.box(7, min(16, y), 9, max(16, y))
            t.box(min(x, 8), 15, max(x, 8), 17)
            t.gem(8, 16, 8, 8)
    for name, n in (("spark", 1), ("crystal", 2)):
        t = Tile(name, n)
        t.flare(t.w / 2, 16, t.w / 2, 14)
    t = Tile("petal", 4)
    for i in range(4):
        x = 8 + i * 16
        t.gem(x, 16, 8, 5 if i in (0, 3) else 11)
        t.gem(x, 16, 4, 3 if i in (0, 3) else 7, True)


# Original seven-row display lettering. Each word is one selectable glyph.
LETTERS = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (15, 16, 16, 16, 16, 16, 15),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (15, 16, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (31, 4, 4, 4, 4, 4, 31),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 25, 21, 19, 19, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 27, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
}


def logo(word, cells):
    t = Tile(word, cells)
    skew = 6 if word in ("RELAY", "STARFALL") else 0
    pitch = (t.w - skew * (1 / 7 if word.endswith("L") else 1)) / (6 * len(word) - 1)
    for i, letter in enumerate(word):
        for row, bits in enumerate(LETTERS[letter]):
            for col in range(5):
                if bits & (16 >> col):
                    x = (6 * i + col) * pitch
                    y = 2 + row * 4
                    l = x + (7 - row) * skew / 7
                    b = x + (6 - row) * skew / 7
                    t.shape([(l, y), (l + pitch, y), (b + pitch, y + 4), (b, y + 4)])


def console():
    for label, width in (
        ("RELAY", 11),
        ("STARFALL", 17),
        ("SIDEBAND", 16),
        ("LOOM", 9),
    ):
        logo(label, width)
    for i, values in enumerate(
        (
            (2, 3, 4, 6, 3, 3, 5, 8, 6, 5, 7, 5, 4, 5, 3, 2, 4, 2, 1, 1),
            (1, 1, 3, 6, 7, 4, 3, 2, 3, 5, 6, 7, 9, 7, 8, 5, 5, 3, 4, 3),
            (3, 5, 3, 2, 5, 8, 7, 8, 6, 2, 2, 3, 6, 8, 7, 4, 3, 2, 1, 1),
            (1, 2, 1, 1, 3, 1, 4, 2, 5, 2, 3, 6, 3, 8, 4, 7, 9, 6, 9, 7),
        )
    ):
        t = Tile(f"trace{i}", 10)
        for j, v in enumerate(values):
            x = j * (t.w - 5) / (len(values) - 1)
            t.box(x, 27 - v * 2.5, x + 5, 27)
    t = Tile("relay", 3)
    for i in range(3):
        x = i * 13
        t.shape([(x, 29), (x + 12, 3), (x + 22, 3), (x + 10, 29)])
    t = Tile("stack", 2)
    for y in (8, 15, 22):
        t.shape([(0, y), (16, y - 6), (32, y), (16, y + 6)])
        t.shape([(6, y), (16, y - 3), (26, y), (16, y + 3)], True)
    t = Tile("code", 2)
    for x, s in ((0, 1), (32, -1)):
        t.shape(
            [
                (x, 16),
                (x + 9 * s, 6),
                (x + 12 * s, 9),
                (x + 6 * s, 16),
                (x + 12 * s, 23),
                (x + 9 * s, 26),
            ]
        )
    t.shape([(11, 29), (17, 3), (21, 3), (15, 29)])
    t = Tile("scan", 2)
    for x, dx in ((0, 1), (32, -1)):
        for y, dy in ((2, 1), (30, -1)):
            t.box(x, y, x + dx * 11, y + dy * 3)
            t.box(x, y, x + dx * 3, y + dy * 10)
    t.disc(16, 16, 6)
    t = Tile("flight", 2)
    t.shape([(0, 14), (32, 1), (21, 31), (14, 20), (26, 7), (11, 17)])
    for name in ("step", "empty"):
        t = Tile(name, 1)
        t.shape([(0, 25), (6, 7), (16, 7), (10, 25)])
        if name == "empty":
            t.shape([(3, 23), (8, 9), (13, 9), (8, 23)], True)
    t = Tile("heart", 2)
    t.shape(
        [
            (0, 9),
            (4, 9),
            (4, 5),
            (12, 5),
            (12, 9),
            (20, 9),
            (20, 5),
            (28, 5),
            (28, 9),
            (32, 9),
            (32, 17),
            (28, 17),
            (28, 21),
            (24, 21),
            (24, 25),
            (20, 25),
            (20, 29),
            (12, 29),
            (12, 25),
            (8, 25),
            (8, 21),
            (4, 21),
            (4, 17),
            (0, 17),
        ]
    )
    t.box(5, 10, 10, 14, True)


def pixel_band(name, art):
    """Convert four scanlines of original pixel lettering into one row glyph."""
    w = max(map(len, art))
    tile = Tile(name, w // 2)
    pitch = tile.w / w
    for row, line in enumerate(art):
        for pos, c in enumerate(line):
            if c == "#":
                tile.box(pos * pitch, row * 8, (pos + 1) * pitch, (row + 1) * 8)


def arcade():
    # Left wing, mirrored to the right. Each row has its own silhouette.
    wing = [
        [
            "##......................",
            "..###...................",
            "..######................",
            "....##########..........",
        ],
        [
            "....##############......",
            "......################..",
            "##......##########..####",
            "####......##########..##",
        ],
        [
            "..########..############",
            "....####################",
            "......##########...#####",
            "........##########...###",
        ],
        [
            "....####....##########..",
            "......##########..######",
            "........##########..####",
            "............##########..",
        ],
        [
            "........######..########",
            "......######..########..",
            "......##......######....",
            "....##......####........",
        ],
        [
            "..........####....##....",
            "........####....##......",
            "........##....##........",
            "......##................",
        ],
    ]
    # Crop only empty *pairs* of columns so the origin stays on the cell grid.
    for y, rows in enumerate(wing):
        left = min(r.index("#") for r in rows)
        right = max(r.rindex("#") for r in rows) + 1
        for i in (0, 1):
            data = [r[left:right] for r in rows]
            if i:
                data = [r[::-1] for r in data]
            pixel_band(f"wing{y}{i}", data)
    face = [
        [
            "##..............##",
            "####..........####",
            "..####......####..",
            "..##############..",
        ],
        [
            "##..############..##",
            "####################",
            "####..########..####",
            "..####..####..####..",
        ],
        [
            "######........######",
            "..######....######..",
            "....####....####....",
            "......##....##......",
        ],
        [
            "##......####......##",
            "####....####....####",
            "..######....######..",
            "..################..",
        ],
        [
            "##..###..##..###..##",
            "..##..########..##..",
            "..##....####....##..",
            "....##...##...##....",
        ],
        [
            "##....####....##",
            "##.....##.....##",
            "..##........##..",
            "..##........##..",
        ],
    ]
    for i, rows in enumerate(face):
        pixel_band(f"mask{i}", rows)
    pixel_band(
        "fighter0",
        ["......##......", "......##......", "..##.####.##..", "#.###.##.###.#"],
    )
    pixel_band(
        "fighter1",
        ["##############", "###..####..###", "##...#..#...##", "#...........#"],
    )
    pixel_band(
        "drone", ["##..####..##", "############", "..##....##..", "##..####..##"]
    )
    pixel_band("bolt", ["##", "##", "##", ".."])
    pixel_band("ion", ["..##..", "######", "..##..", "#....#"])
    pixel_band("missile", ["..##..", "######", ".####.", "..##.."])
    t = Tile("target", 2)
    for x, dx in ((0, 1), (32, -1)):
        for y, dy in ((4, 1), (28, -1)):
            t.box(x, y, x + dx * 8, y + dy * 2)
            t.box(x, y, x + dx * 2, y + dy * 6)
    t.gem(16, 16, 4)
    for i in range(4):
        t = Tile(f"burst{i}", 2)
        for j in range(8):
            a = pi * j / 4
            x = 16 + (6 + 2 * i) * cos(a)
            y = 16 + (6 + 2 * i) * sin(a)
            t.box(x - 2, y - 2, x + 2, y + 2)
        t.box(0, 15, 2, 17)
        t.box(30, 15, 32, 17)


def sound():
    # Cover art. Every horizontal strip is a single glyph with its own ink color.
    from random import Random

    rng = Random(8)
    for row in range(12):
        t = Tile(f"cover{row}", 24)
        if row < 6:
            # Clip the disc at successive row boundaries. The cloud bands
            # at the outer edges share the same radius-independent grid.
            for i in range(32):
                y = row * 32 + i
                if 52 <= y < 166:
                    a = (57**2 - (y + 0.5 - 109) ** 2) ** 0.5
                    t.box(192 - a, i, 192 + a, i + 1)
            for x, s in ((0, 1), (384, -1)):
                for j in range(3):
                    u = rng.randrange(19, 75) + j * 9
                    y = 5 + 9 * j + rng.randrange(-3, 3)
                    t.shape(
                        [(x, y), (x + s * u, y), (x + s * (u + 7), y + 2), (x, y + 2)]
                    )
                    if j == 1:
                        t.box(x + u * s * 0.35, y - 3, x + u * s * 0.85, y + 1)
            if row < 3:
                for i in range(5):
                    x = rng.randrange(102, 282)
                    if not (124 < x < 260 and row):
                        t.flare(x, rng.randrange(6, 26), rng.randrange(2, 5), 5)
            if row == 5:
                # Distant peaks.
                ridge = [
                    (0, 2),
                    (32, 12),
                    (45, 6),
                    (92, 17),
                    (112, 13),
                    (131, 22),
                    (162, 15),
                    (186, 29),
                    (240, 11),
                    (255, 15),
                    (283, 6),
                    (329, 17),
                    (355, 13),
                    (384, 3),
                ]
                t.shape(ridge + [(384, 32), (0, 32)])
        elif row in (6, 7, 8):
            # Darker overlapping ridges, with conifers growing toward the edges.
            crest = []
            for x in range(0, 385, 2):
                a = x / 384
                y = (
                    15
                    + 7 * sin(a * 6 + row * 2)
                    + 5 * sin(a * 15 + row)
                    + 3 * sin(a * 26 + row * 3)
                    + rng.uniform(-1.5, 1.5)
                )
                y = max(2, min(y, 29))
                crest.append((x, y))
                if row > 6 and x > 4 and x < 380 and rng.random() < 0.48:
                    h = min(
                        y - 0.5, rng.uniform(5, 14) if row == 8 else rng.uniform(3, 8)
                    )
                    t.shape([(x - h * 0.25, y + 2), (x, y - h), (x + h * 0.25, y + 2)])
            t.shape(crest + [(384, 32), (0, 32)])
        else:
            for i in range(3):
                x = 192 + rng.randint(-13, 13)
                w = (12 - row) * 16 + rng.randint(-8, 8)
                y = 5 + i * 10
                t.box(x - w, y, x + w, y + 2.5)
                for start, sign in ((0, 1), (384, -1)):
                    t.box(start, y, start + sign * rng.randint(15, 100), y + 1.5)
                    a = rng.randint(45, 118)
                    t.box(start + sign * a, y + 4, start + sign * (a + 23), y + 5)
    for m in range(12):
        t = Tile(f"wave{m}", 2)
        for i in range(6):
            h = 1 + min(14, m * 1.25) * (0.38 + rng.random() * 0.62)
            t.box(i * 5.6, 16 - h, i * 5.6 + 4, 16 + h)
    for i in (-1, 1):
        t = Tile("next" if i == 1 else "prev", 2)
        x = 0 if i == 1 else 32
        for j in (0, 14):
            u = x + i * j
            t.shape([(u, 5), (u + i * 14, 16), (u, 27)])
        t.box(x + i * 29, 5, x + i * 32, 27)
    t = Tile("play", 2)
    t.shape([(0, 2), (32, 16), (0, 30)])
    t = Tile("pause", 2)
    t.box(0, 2, 11, 30)
    t.box(21, 2, 32, 30)
    t = Tile("disc", 2)
    t.disc(16, 16, 16)
    t.disc(16, 16, 10, True)
    t.disc(16, 16, 5)


def wave_pairs():
    """Two-column transitions. Each end contributes half a shared bar."""
    for left in range(10):
        for right in range(10):
            t = Tile(f"wavePair{left}{right}", 2)
            for i in range(6):
                x = t.w * i / 5
                blend = (1 - cos(pi * i / 5)) / 2
                h = 1.25 + 1.5 * (left + (right - left) * blend)
                t.box(max(0, x - 2), 16 - h, min(t.w, x + 2), 16 + h)


def save():
    fb = FontBuilder(1024, isTTF=True)
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (512, 0)}
    mapping = {}
    cmap = {}
    for cp, (name, tile) in enumerate(tiles.items(), 0xE200):
        glyphs[name] = tile.pen.glyph()
        metrics[name] = (tile.w * 32, 0)
        mapping[name] = [cp, tile.w // 16]
        cmap[cp] = name
    if max(cmap) > 0xE3FF:
        raise ValueError("Expand the symbol map")
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    for name in tiles:
        g = glyphs[name]
        if (
            g.xMin != 0
            or g.xMax != min(32767, metrics[name][0])
            or g.yMax > 768
            or g.yMin < -256
        ):
            raise ValueError((name, g.xMin, g.xMax, g.yMin, g.yMax))
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=768, descent=-256)
    fb.setupNameTable(
        {
            **OFL_NAMES,
            "familyName": "Ornament Grid",
            "styleName": "Regular",
            "fullName": "Ornament Grid Regular",
            "psName": "OrnamentGrid-Regular",
            "version": "Version 1.400",
            "uniqueFontIdentifier": "OrnamentGrid-Regular-1.4",
        }
    )
    fb.setupOS2(
        sTypoAscender=768, sTypoDescender=-256, usWinAscent=768, usWinDescent=256
    )
    fb.setupPost()
    fb.setupMaxp()
    fb.font["head"].fontRevision = 1.4
    fb.font.recalcTimestamp = False
    fb.font["head"].created = fb.font["head"].modified = 3859747200
    fb.save(ROOT / "font/OrnamentGrid-Regular.ttf")
    build_starfall(Tile, ROOT, mapping)
    (ROOT / "demo/grid.json").write_text(
        "{\n"
        + ",\n".join(f'  "{name}": [{cp}, {n}]' for name, (cp, n) in mapping.items())
        + "\n}\n"
    )
    print(
        f"Ornament Grid: {len(cmap)} glyphs. Starfall Mono: {len(mapping) - len(cmap)} glyphs."
    )


if __name__ == "__main__":
    borders()
    console()
    arcade()
    sound()
    add_art(Tile)
    add_neon(Tile)
    aim = Tile("aim", 9)
    aim.shape([(0, 5), (14, 5), (19, 10), (49, 10), (54, 14), (11, 14)])
    aim.shape([(144, 5), (130, 5), (125, 10), (95, 10), (90, 14), (133, 14)])
    aim.shape([(54, 22), (72, 4), (90, 22), (72, 15)])
    wave_pairs()
    save()
