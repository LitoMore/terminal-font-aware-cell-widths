"""Starfall vector art for the monochrome demo and optional color example."""

from engraving import disc, emit, mirror, path, ring, star
from font_metadata import OFL_NAMES
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from shapely import box, union_all
from shapely.affinity import rotate, scale, translate


class Art:
    def __init__(self):
        self.layers = []

    def add(self, color, *shapes):
        shapes = [path(s) if isinstance(s, str) else s for s in shapes]
        shape = union_all(shapes).simplify(0.12)
        self.layers.append((color, shape))


# Paint from the deepest recesses to the specular highlights.
BLACK, DEEP, IRON, SLATE = "090f27", "192241", "2c4065", "485e83"
STEEL, ICE, PEARL, WHITE = "698bb0", "9abed6", "d0e5eb", "f7ffff"
RED, EMBER, FIRE, GOLD = "932742", "e84239", "ff722f", "ffbf50"
BLUE, CYAN, GLINT = "127ed8", "2ce7fd", "c1ffff"


def bolt(a, x, y, r=4):
    a.add(BLACK, disc(x, y, r))
    a.add(STEEL, disc(x, y - 1, r * 0.55))


def collar(a, x, y, r):
    """Beveled rotary coupling with indexing marks."""
    for color, f in [
        (BLACK, 1.07),
        (SLATE, 1),
        (IRON, 0.93),
        (DEEP, 0.78),
        (BLACK, 0.71),
        (STEEL, 0.52),
        (IRON, 0.45),
        (BLACK, 0.28),
    ]:
        a.add(color, disc(x, y, r * f))
    a.add(ICE, ring(x, y, r, r * 0.06) & box(x - r, y - r, x + r, y - 0.3 * r))
    a.add(
        STEEL,
        *[
            rotate(
                box(x - r * 0.035, y - r * 0.92, x + r * 0.035, y - r * 0.8),
                i * 30,
                origin=(x, y),
            )
            for i in range(12)
        ],
    )


def hull(a):
    p = a.add
    # The keel hangs below the command tower. Two long coolant loops connect
    # the port railgun to the armored trunk below the bridge.
    for i in range(3):
        d = f"180 223 C268 {405 - i * 37} 494 {406 - i * 33} 574 229"
        for color, w in [(BLACK, 19), (IRON, 12), (STEEL, 3)]:
            p(color, path(d, w))
    p(
        BLACK,
        "194 111 L391 78 526 99 795 107 854 190 770 287 535 297 466 351 373 332 314 255 206 240 Z",
    )
    p(IRON, "277 178 L553 177 541 302 461 341 390 322 341 242 Z")
    p(SLATE, "367 281 L484 305 465 336 392 316 Z")
    p(DEEP, "363 260 L484 276 469 302 381 277 Z", "428 324 L442 302 474 309 461 331 Z")
    p(CYAN, "385 274 L462 286 455 292 390 281 Z")
    for x in (397, 407, 417, 427):
        p(BLACK, path(f"{x} {295 + (x - 397) * 0.2} l5 1 -5 13 -5 -1 Z"))
    # Bridge, antenna array and black glass.
    p(
        SLATE,
        "316 100 L288 17 312 24 393 86 Z",
        "346 86 L340 5 352 13 376 78 Z",
        "395 100 L421 38 474 43 516 104 Z",
    )
    p(
        ICE,
        "288 17 L312 24 390 84 372 76 Z",
        "340 5 L352 13 370 62 Z",
        "421 38 L474 43 481 52 415 48 Z",
    )
    p(EMBER, "295 33 L321 42 339 57 302 47 Z")
    p(DEEP, "418 52 L487 56 496 67 404 62 Z")
    p(
        CYAN,
        *[
            box(x, 55 + (x - 423) * 0.065, x + 9, 59 + (x - 423) * 0.065)
            for x in range(423, 476, 13)
        ],
    )
    p(ICE, box(445, 10, 448, 41), box(454, 25, 456, 41), box(394, 34, 396, 86))
    p(EMBER, disc(446, 10, 4), disc(395, 35, 3))
    p(IRON, "327 97 L379 60 539 77 623 133 388 144 Z")
    p(ICE, "379 60 L539 77 562 93 358 75 Z")
    p(PEARL, "379 60 L500 73 368 69 Z")
    p(BLACK, "352 80 L567 99 595 118 362 106 Z")
    for i in range(15):
        x = 377 + 13 * i
        p((CYAN, GLINT, BLUE)[i % 3], path(f"{x} {87 + i * 1.2} l9 1 5 8 -10 -1 Z"))
    # Flared bow. The lit ridges separate the stepped plates.
    p(DEEP, "305 110 L535 121 614 161 543 278 448 298 365 269 Z")
    p(SLATE, "317 111 L541 126 575 143 504 225 380 199 Z")
    p(ICE, "321 106 L506 119 561 143 431 159 351 142 Z")
    p(PEARL, "321 106 L480 116 522 134 400 128 Z")
    p(WHITE, "325 106 L470 115 391 116 Z")
    p(IRON, "450 157 L565 142 516 195 480 197 Z")
    p(DEEP, "355 151 L421 163 463 218 385 193 Z")
    p(BLACK, "370 166 L420 177 439 203 385 187 Z")
    p(CYAN, "375 171 L417 181 424 190 381 179 Z")
    p(SLATE, "353 190 L459 220 515 200 509 260 451 282 383 252 Z")
    p(ICE, "353 190 L459 220 448 238 370 218 Z")
    p(PEARL, "353 190 L452 219 392 209 Z")
    p(IRON, "451 241 L509 212 509 256 452 279 Z")
    for i in range(5):
        p(BLACK, path(f"{388 + i * 10} {226 + i * 2.8} l7 2 7 18 -7 -2 Z"))
    p(EMBER, "457 223 L493 208 489 216 456 233 Z")
    for x, y in [(422, 138), (438, 142), (464, 263), (389, 121)]:
        bolt(a, x, y)


def starboard(a):
    p = a.add
    # A swept array of foils on a hinged spar. The underside is in shadow.
    p(BLACK, "555 86 L711 66 768 103 952 24 904 157 1001 111 951 239 748 301 545 206 Z")
    p(
        IRON,
        "599 110 L622 34 650 4 677 15 705 103 Z",
        "700 109 L780 42 805 45 784 112 Z",
    )
    p(
        STEEL,
        "602 108 L622 34 650 4 658 11 648 98 Z",
        "703 109 L780 42 793 44 739 101 Z",
    )
    p(ICE, "622 34 L650 4 649 20 621 50 Z")
    p(RED, "614 65 L646 41 648 60 611 86 Z")
    p(SLATE, "757 128 L990 16 935 111 830 175 Z")
    p(ICE, "757 128 L938 34 990 16 863 112 Z")
    p(WHITE, "757 128 L938 34 990 16 903 56 Z")
    p(DEEP, "844 130 L972 39 947 76 884 121 Z")
    p(CYAN, "878 111 L961 55 951 67 896 108 Z")
    p(EMBER, "818 96 L880 65 848 111 812 131 Z")
    p(RED, "812 131 L848 111 838 128 803 144 Z")
    p(IRON, "709 200 L999 104 953 224 821 279 724 269 Z")
    p(SLATE, "799 182 L1002 104 960 192 846 236 Z")
    p(ICE, "834 173 L1002 104 980 132 831 198 Z")
    p(PEARL, "834 173 L1002 104 933 140 839 183 Z")
    p(BLACK, "870 198 L967 155 947 196 849 240 Z")
    for i in range(6):
        x = 872 + i * 14
        p(BLUE, path(f"{x} {201 - i * 6} l10 -4 -11 26 -10 4 Z"))
        p(CYAN, path(f"{x} {201 - i * 6} l10 -4 -6 16 -10 4 Z"))
    p(STEEL, "823 270 L953 215 922 254 808 302 Z")
    p(DEEP, "808 302 L913 258 852 298 792 313 Z")
    p(EMBER, "930 202 L950 193 943 210 923 218 Z")
    collar(a, 780, 199, 83)
    p(BLACK, "797 135 L845 151 870 198 847 252 826 250 840 199 Z")
    p(SLATE, "797 135 L845 151 870 198 862 211 835 169 Z")
    p(ICE, "797 135 L845 151 854 168 831 155 Z")
    p(CYAN, "841 184 L851 202 836 235 831 232 845 202 Z")
    p(STEEL, "603 87 L701 60 805 104 845 146 815 170 727 105 Z")
    p(PEARL, "603 87 L701 60 788 95 674 83 Z")
    p(ICE, "625 96 L725 114 795 180 785 252 763 273 759 185 Z")
    p(IRON, "727 128 L795 180 785 252 780 191 Z")
    p(SLATE, "744 282 L819 233 815 278 768 332 713 344 Z")
    p(ICE, "744 282 L819 233 792 266 736 311 Z")
    p(EMBER, "757 301 L794 270 784 293 749 323 Z")
    for i in range(4):
        p(DEEP, path(f"{707 + 15 * i} {78 + i * 6} l10 4 -7 9 -10 -4 Z"))
    bolt(a, 811, 138, 6)
    bolt(a, 826, 150)


def railgun(a):
    p = a.add
    # Counterweight, red shoulder fairing, then the foreshortened barrel.
    p(IRON, "44 54 L216 78 342 170 278 226 128 168 Z")
    p(STEEL, "44 54 L216 78 259 105 89 88 Z")
    p(ICE, "44 54 L216 78 122 72 Z")
    p(DEEP, "66 92 L203 111 220 139 102 121 Z")
    p(CYAN, "83 100 L175 111 182 117 95 107 Z")
    collar(a, 299, 184, 83)
    p(RED, "94 125 L171 51 266 53 353 116 338 160 253 191 106 199 Z")
    p(EMBER, "94 125 L171 51 266 53 326 96 253 134 165 141 Z")
    p(FIRE, "125 102 L171 51 266 53 285 68 177 66 Z")
    p(GOLD, "161 62 L171 51 249 53 176 57 Z")
    p(PEARL, "200 52 L220 52 174 109 150 112 Z", "228 52 L236 52 199 102 189 105 Z")
    p(DEEP, "269 68 L309 96 259 117 213 111 Z")
    for i in range(5):
        p(SLATE, path(f"{265 + i * 8} {74 + i * 5} l4 3 -36 29 -9 0 Z"))
    p(BLACK, "62 189 L177 117 260 119 329 184 260 310 143 364 61 305 Z")
    p(IRON, "77 195 L178 126 266 122 321 180 267 268 122 345 Z")
    p(STEEL, "86 184 L178 126 266 122 282 140 157 193 Z")
    p(ICE, "86 184 L178 126 253 125 154 161 Z")
    p(PEARL, "89 181 L178 126 197 126 129 161 Z")
    p(DEEP, "198 221 L287 145 312 180 265 253 202 292 Z")
    p(SLATE, "187 320 L241 226 326 192 297 279 222 329 Z")
    p(ICE, "241 226 L326 192 309 211 232 244 Z")
    for i in range(5):
        p(BLACK, path(f"{247 + i * 14} {247 - i * 5.7} l10 -4 -19 44 -10 4 Z"))
        p(FIRE, path(f"{247 + i * 14} {248 - i * 5.7} l7 -3 -5 12 -7 3 Z"))
    p(IRON, "214 333 L296 283 272 317 194 356 Z")
    p(GOLD, "245 322 L292 293 284 305 237 334 Z")
    p(BLACK, "226 200 L261 171 292 165 288 179 243 211 Z")
    p(EMBER, "235 200 L264 177 283 173 257 191 Z")
    p(STEEL, "219 154 L248 140 262 142 230 159 Z")
    # Offset barrel rim, fluted braces and recessed blue muzzle.
    collar(a, 140, 259, 103)
    p(IRON, ring(140, 259, 93, 12))
    p(STEEL, ring(140, 259, 93, 4) & box(42, 148, 241, 248))
    for color, r, w in [
        (BLUE, 72, 7),
        (CYAN, 72, 3),
        (SLATE, 59, 8),
        (IRON, 51, 17),
        (BLUE, 31, 6),
        (CYAN, 21, 4),
    ]:
        p(color, ring(140, 259, r, w))
    p(BLACK, disc(140, 259, 14))
    for i in range(12):

        def spin(d, angle=i * 30):
            return rotate(path(d), angle, origin=(140, 259))

        p(BLACK, spin("128 173 L152 173 159 207 144 228 130 221 Z"))
        p(STEEL, spin("129 175 L147 175 150 192 135 193 Z"))
        p(ICE, spin("129 175 L147 175 146 180 131 180 Z"))
        p(BLUE, spin("135 200 L149 199 144 218 141 219 Z"))
    for x, y in [(78, 180), (186, 144), (339, 127), (278, 292)]:
        bolt(a, x, y, 5)


def reactor(a, hit):
    x, y = 648, 232
    p = a.add

    def wheel(color, r, w):
        p(color, ring(x, y, r, w))

    def repeat(color, shape, n, offset=0):
        p(
            color,
            *[rotate(shape, i * 360 / n + offset, origin=(x, y)) for i in range(n)],
        )

    # Radial shutter blades and a bright vertical plasma column.
    p(BLACK, disc(x, y, 145))
    wheel(IRON, 141, 20)
    wheel(ICE, 142, 3)
    repeat(STEEL, box(644, 93, 652, 104), 48)
    wheel(BLACK, 122, 32)
    repeat(SLATE, path("591 103 L670 88 699 104 690 124 613 140 586 128 Z"), 8, 8)
    repeat(ICE, path("591 103 L670 88 699 104 666 99 589 111 Z"), 8, 8)
    repeat(DEEP, path("590 114 L681 99 668 112 594 126 Z"), 8, 8)
    repeat(
        EMBER if not hit else WHITE, path("613 114 L658 106 652 112 619 119 Z"), 8, 8
    )
    wheel(RED, 108, 14)
    wheel(FIRE, 106, 3)
    repeat(GOLD, box(646, 127, 650, 135), 48)
    wheel(BLACK, 96, 26)
    repeat(IRON, path("612 146 L638 140 677 172 656 179 Z"), 16)
    repeat(STEEL, path("612 146 L620 144 661 175 652 172 Z"), 16)
    for color, r in [
        ("672340", 76),
        ("bd2439", 71),
        ("f53a25", 63),
        ("ff691f", 55),
        ("ff981f", 49),
        ("ffcb36", 42),
        ("ffec8c", 35),
    ]:
        p(WHITE if hit and r <= 63 else color, disc(x, y, r))
    wheel(GOLD, 76, 3)
    wheel(WHITE, 53, 2)
    p(RED if not hit else EMBER, "648 176 L674 227 648 289 622 235 Z")
    p(
        WHITE if not hit else GOLD,
        "648 196 L662 231 648 268 634 234 Z",
        star(x, y, 86, 13),
    )
    p(WHITE, star(617, 187, 16, 20), disc(694, 247, 4))
    if hit:
        p(WHITE, star(x, y, 187, 150), star(707, 287, 31, 31), star(546, 168, 22, 22))


def carrier(hit):
    a = Art()
    # Sparse range marks delimit the twelve complete rows.
    for i in range(12):
        y = i * 32 + 12
        w = 12 if i % 3 == 0 else 5
        a.add("425182", box(0, y, w, y + 3), box(1024 - w, y, 1024, y + 3))
    for x, y in [
        (120, 26),
        (42, 134),
        (245, 27),
        (300, 353),
        (974, 288),
        (870, 332),
        (810, 22),
        (536, 56),
        (544, 343),
        (74, 359),
        (953, 346),
    ]:
        a.add("57669c", star(x, y, 5, 10))
    hull(a)
    starboard(a)
    railgun(a)
    reactor(a, hit)
    return a


def fighter(hit):
    a = Art()

    def paint(color, *parts):
        shape = union_all([path(s) if isinstance(s, str) else s for s in parts])
        a.add(color, translate(mirror(shape), 104, 0))

    # Wingtip beacons and vapor trails give every band the same ink width.
    paint("416196", box(101, 21, 104, 26), box(101, 118, 104, 121))
    paint(STEEL, "103 36 L104 83 99 80 Z")
    paint(EMBER, box(100, 42, 104, 52))
    paint(BLUE, "29 76 L44 76 39 106 34 127 31 103 Z", "0 77 L13 77 0 119 Z")
    paint(CYAN, "30 77 L41 77 34 116 Z", "0 85 L8 81 0 108 Z")
    paint(WHITE, "32 82 L39 82 34 106 Z")
    paint(IRON, "9 31 L24 51 52 30 101 81 100 96 54 82 36 93 0 92 Z")
    paint(ICE, "14 36 L31 39 97 75 97 87 63 69 9 67 Z")
    paint(WHITE, "10 32 L32 36 96 75 53 57 15 48 Z")
    paint(RED, "53 52 L97 75 99 91 52 72 Z")
    paint(EMBER, "53 48 L95 72 81 73 52 61 Z")
    paint(PEARL, "82 56 L89 44 95 49 104 84 88 76 Z")
    paint(EMBER, "88 43 L93 49 96 62 88 56 Z")
    paint(BLACK, "18 56 L33 24 45 30 51 66 42 91 23 91 Z")
    paint(STEEL, "20 57 L34 28 43 37 48 63 41 86 24 86 Z")
    paint(PEARL, "21 57 L34 28 36 52 31 75 22 68 Z")
    paint(CYAN, box(26, 82, 41, 88))
    paint(EMBER, "20 48 L37 17 31 53 20 70 Z")
    paint(WHITE, "20 48 L37 17 25 45 Z")
    paint(SLATE, "0 0 L9 16 22 54 16 80 0 96 Z")
    paint(PEARL, "0 0 L8 20 17 54 0 86 Z")
    paint(WHITE, "0 1 L4 26 0 50 Z")
    paint(EMBER, "0 43 L13 57 7 76 0 85 Z")
    paint(DEEP, "0 17 C8 28 11 44 0 55 Z")
    paint(BLUE, "0 22 C7 32 7 42 0 48 Z")
    paint(GLINT, "0 24 L4 36 0 33 Z")
    paint(IRON, "7 68 L18 51 13 76 0 87 Z")
    paint(PEARL, "8 68 L17 54 13 67 4 78 Z")
    paint(RED, "54 63 L76 74 56 69 Z")
    paint(WHITE, "42 46 L67 57 47 51 Z")
    paint(DEEP, "29 65 L44 58 42 78 26 78 Z")
    for y in (65, 70, 75):
        paint(STEEL, path(f"29 {y} l12 -3 0 2 -12 3 Z"))
    paint(CYAN, "45 67 L63 73 47 71 Z")
    if hit:
        paint("ff3266", "0 5 L23 56 96 76 39 74 0 100 Z")
        paint(WHITE, star(0, 52, 40, 52))
    return a


def cell_grid(cols, rows, zoom=1):
    grid = Art()
    w, h = cols * 16 * zoom, rows * 32 * zoom
    area = box(0, 0, w, h)
    for ink, t in (("06122794", 0.9), ("b4ddff80", 0.45)):
        grid.add(
            ink,
            *(box(x - t, 0, x + t, h) & area for x in range(0, w + 1, 16 * zoom)),
            *(box(0, y - t, w, y + t) & area for y in range(0, h + 1, 32 * zoom)),
        )
    return grid


def mark_cell(art, x, y, zoom):
    frame = box(x, y, x + 16 * zoom, y + 32 * zoom)
    for color, w in (
        ("130f22", 3 if zoom == 1 else 5),
        ("ffdf55", 1.9 if zoom == 1 else 3),
    ):
        art.add(color, frame - frame.buffer(-w, join_style="mitre"))


def engraved(art, *, small=False):
    """Separate lit faces, engraved shadows and hatched metal before slicing."""
    from shapely import Polygon

    # Flatten the stack first. Hatching must line up across faces and rows.
    masks = {}
    paint = {
        BLACK: 0,
        DEEP: 0,
        IRON: 0,
        RED: 0,
        SLATE: 1,
        STEEL: 2,
        BLUE: 4,
        EMBER: 3,
        ICE: 4,
        "672340": 0,
        "bd2439": 1,
        "f53a25": 0,
        "ff691f": 2,
        "ff981f": 0,
        "ffcb36": 4,
        "ffec8c": 4,
        "ff3266": 1,
    }
    # Keep cables, light panels and small details solid at terminal sizes.
    if small:
        paint.update({STEEL: 4, SLATE: 0, BLUE: 0, EMBER: 1, ICE: 2})
    covered = Polygon()
    for color, shape in reversed(art.layers):
        tone = paint.get(color, 4)
        if tone:
            masks.setdefault(tone, []).append(shape - covered)
        covered = covered | shape
    masks = {k: union_all(parts) for k, parts in masks.items()}
    output = [masks[4]]
    for tone, pitch, thickness in ((1, 8, 1.9), (2, 7, 3.7), (3, 7, 5)):
        if tone not in masks:
            continue
        hatch = union_all(
            [
                Polygon(
                    [
                        (x, 0),
                        (x + thickness, 0),
                        (x - 384 + thickness, 384),
                        (x - 384, 384),
                    ]
                )
                for x in range(0, 1410, pitch)
            ]
        )
        output.append(masks[tone] & hatch)
    return union_all(output).simplify(0.08)


def damaged_engine(ink, offline):
    """Break the blades inside the casing without changing either mounting edge."""
    center = (140, 259)

    def radial(d, angle):
        return rotate(path(d), angle, origin=center)

    # Cracks widen towards the rim. Missing blade tips expose the axle.
    cuts = [
        path("138 253 L79 225 94 209 107 223 111 202 127 215 Z"),
        path("144 262 L207 276 203 308 182 288 170 304 Z"),
        path("155 238 L174 206 179 212 193 168 188 203 201 199 178 232 Z"),
        path("124 275 L109 311 101 309 92 350 92 322 81 326 109 279 Z"),
    ]
    missing = disc(*center, 37) | union_all(cuts)
    if offline:
        missing |= disc(*center, 65)
        missing |= union_all(
            [
                radial("131 207 L118 171 144 187 152 160 162 197 175 189 149 217 Z", a)
                for a in (0, 90, 173, 239)
            ]
        )
        metal = [ring(*center, 51, 2.8), ring(*center, 43, 1.5)]
        metal.extend(
            radial("129 215 L140 229 143 221 146 235 161 210 Z", a)
            for a in (0, 95, 155, 208, 296)
        )
        metal = [(part - disc(*center, 33)) - union_all(cuts) for part in metal]
        # A sheared shaft and crossed braces read clearly even at 11 px per cell.
        metal.extend([path("119 238 L161 280", 9), path("161 238 L119 280", 9)])
    else:
        metal = [
            ring(*center, 31, 3),
            path("134 238 L146 238 143 265 137 265 Z"),
            disc(140, 275, 4.5),
            star(88, 215, 12, 19),
            star(201, 287, 14, 20),
            star(178, 189, 7, 14),
        ]
    return (ink - missing) | union_all(metal)


def build_starfall(tile, root, mapping):
    """Export independently replaceable pieces of a monochrome spacecraft."""
    fb = FontBuilder(1024, isTTF=True)
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (512, 0)}
    cmap = {}

    def glyph(name, ink, cells, cp=None):
        t = tile(name, cells, register=False)
        emit(t, ink)
        g = t.pen.glyph()
        g.recalcBounds(glyphs)
        if g.xMin or g.xMax != min(32767, cells * 512):
            raise ValueError((name, g.xMin, g.xMax))
        if cp is None:
            cp = max(cmap) + 1
        if cp in cmap or name in mapping:
            raise ValueError(name)
        glyphs[name] = g
        metrics[name] = (cells * 512, 0)
        cmap[cp] = name
        mapping[name] = [cp, cells]

    def slice_row(art, row, start, end):
        x, y = start * 16, row * 32
        return translate(art & box(x, y, end * 16, y + 32), -x, -y)

    def piece(name, ink, cells, cp=None):
        w = cells * 16
        # Small panel fasteners at split points anchor the measured ink width,
        # even where the armor curves away from the join.
        ink = ink.buffer(0) | box(0, 14, 2, 17) | box(w - 2, 14, w, 17)
        glyph(name, ink, cells, cp)
        # One perimeter per encoded character. No internal column rules.
        rect = box(0, 0, w, 32)
        inset = box(0.61, 0.61, w - 0.61, 31.39)
        frame = rect - inset
        glyph(
            name + "Box",
            (ink & box(1, 1, w - 1, 31)) | frame,
            cells,
            cp + 32 if cp is not None else None,
        )

    boss = engraved(carrier(False))
    hit = engraved(carrier(True))
    for row in range(3):
        piece(f"carrier{row}", slice_row(boss, row, 0, 64), 64, 0xE400 + row)
    for prefix, plane, cp in (
        ("falcon", fighter(False), 0xE418),
        ("falconHit", fighter(True), 0xE41C),
    ):
        art = engraved(plane, small=True)
        for row in range(4):
            glyph(f"{prefix}{row}", slice_row(art, row, 0, 13), 13, cp + row)
    for row in range(3, 12):
        if 5 <= row <= 10:
            piece(f"rim{row}", slice_row(boss, row, 0, 4), 4)
            piece(f"hull{row}", slice_row(boss, row, 14, 31), 17)
        else:
            piece(f"port{row}", slice_row(boss, row, 0, 31), 31)
        piece(f"core{row}", slice_row(boss, row, 31, 50), 19)
        piece(f"flash{row}", slice_row(hit, row, 31, 50), 19)
        piece(f"carrierWing{row}", slice_row(boss, row, 50, 64), 14)
    engine = boss & box(64, 160, 224, 352)
    for state, drawing in enumerate(
        (engine, damaged_engine(engine, False), damaged_engine(engine, True))
    ):
        for row in range(5, 11):
            piece(f"engine{state}r{row}", slice_row(drawing, row, 4, 14), 10)
    setup_face(fb, glyphs, cmap, metrics, "Mono")
    fb.save(root / "font/StarfallMono-Regular.ttf")


def build_color_example(tile, root):
    """Clip paint layers and their fallback outline at the same row boundaries."""
    fb = FontBuilder(1024, isTTF=True)
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (512, 0)}
    palette = {}
    layers = {}
    cmap = {}

    def outline(name, shape, row, cells):
        t = tile(name, cells, register=False)
        emit(t, shape, y=row * 32)
        g = t.pen.glyph()
        if not g.numberOfContours:
            return False
        glyphs[name] = g
        g.recalcBounds(glyphs)
        metrics[name] = (cells * 512, g.xMin)
        return True

    def encode(name, cells):
        cp = 0xE400 + len(cmap)
        cmap[cp] = name
        layers[name] = []

    def paint(name, art, row, cells):
        for i, (color, shape) in enumerate(art.layers):
            layer = f"{name}.{i}"
            if outline(layer, shape, row, cells):
                layers[name].append((layer, palette.setdefault(color, len(palette))))

    def bands(prefix, art, cells, rows):
        fallback = union_all([shape for _, shape in art.layers])
        for row in range(rows):
            name = f"{prefix}{row}"
            encode(name, cells)
            if not outline(name, fallback, row, cells):
                raise ValueError(f"Missing outline for {name}")
            g = glyphs[name]
            if g.xMin or g.xMax != min(32767, cells * 512):
                raise ValueError(f"Incomplete span for {name}")
            paint(name, art, row, cells)

    boss = carrier(False)
    bands("carrier", boss, 64, 12)
    bands("carrierHit", carrier(True), 64, 12)
    bands("falcon", fighter(False), 13, 4)
    bands("falconHit", fighter(True), 13, 4)

    # Each annotated glyph reuses its source outline and color layers. Grid
    # rules are painted last, so they cannot change the measured outline.
    for prefix, cells, rows, focus in (("carrier", 64, 12, 7), ("falcon", 13, 4, 2)):
        lines = cell_grid(cells, rows)
        highlight = box(0, 32 * focus, cells * 16, 32 * (focus + 1))
        lines.add("57f5ff", highlight - highlight.buffer(-1.8, join_style="mitre"))
        if prefix == "carrier":
            mark_cell(lines, 41 * 16, focus * 32, 1)
        for row in range(rows):
            source = f"{prefix}{row}"
            name = f"{prefix}Grid{row}"
            encode(name, cells)
            glyphs[name] = glyphs[source]
            metrics[name] = metrics[source]
            layers[name].extend(layers[source])
            paint(name, lines, row, cells)

    # Five source cells, columns 40–44 of row eight, at five times the scale.
    detail = Art()
    crop = box(39 * 16, 7 * 32, 44 * 16, 8 * 32)
    for color, shape in boss.layers:
        piece = shape.intersection(crop)
        if not piece.is_empty:
            detail.add(
                color, scale(translate(piece, -39 * 16, -7 * 32), 5, 5, origin=(0, 0))
            )
    detail.layers.extend(cell_grid(5, 1, 5).layers)
    mark_cell(detail, 160, 0, 5)
    bands("coreDetail", detail, 25, 5)
    setup_face(fb, glyphs, cmap, metrics, "Color")
    fb.font["CPAL"] = buildCPAL(
        [
            [
                tuple(v / 255 for v in bytes.fromhex(color.ljust(8, "f")))
                for color in palette
            ]
        ]
    )
    fb.font["COLR"] = buildCOLR(
        layers, version=0, glyphMap=fb.font.getReverseGlyphMap()
    )
    fb.save(root / "font/StarfallColor-Regular.ttf")


def setup_face(fb, glyphs, cmap, metrics, style):
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=768, descent=-256)
    fb.setupNameTable(
        {
            **OFL_NAMES,
            "familyName": f"Starfall {style}",
            "styleName": "Regular",
            "fullName": f"Starfall {style} Regular",
            "psName": f"Starfall{style}-Regular",
            "version": "Version 1.100",
            "uniqueFontIdentifier": f"Starfall{style}-Regular-1.1",
        }
    )
    fb.setupOS2(
        sTypoAscender=768, sTypoDescender=-256, usWinAscent=768, usWinDescent=256
    )
    fb.setupPost()
    fb.setupMaxp()
    fb.font["head"].fontRevision = 1.1
    fb.font.recalcTimestamp = False
    fb.font["head"].created = fb.font["head"].modified = 3859747200
