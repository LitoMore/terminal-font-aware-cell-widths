"""Continuous vector drawings, clipped into terminal rows only at font export."""

from math import cos, hypot, pi, sin

from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path
from shapely import LineString, Point, Polygon, box, get_parts, union_all
from shapely.affinity import scale, translate


def path(d, weight=0):
    """Sample the cubic artwork before polygon clipping and grid quantization."""
    pen = RecordingPen()
    parse_path("M" + d, pen)
    pts = []
    for op, args in pen.value:
        if op in ("moveTo", "lineTo"):
            pts.append(args[0])
        elif op == "curveTo":
            a, b, c, f = pts[-1], *args
            count = max(
                6,
                int(
                    (hypot(c[0] - a[0], c[1] - a[1]) + hypot(b[0] - f[0], b[1] - f[1]))
                    ** 0.5
                    * 2
                ),
            )
            for i in range(1, count + 1):
                t = i / count
                u = 1 - t
                pts.append(
                    tuple(
                        u**3 * x + 3 * u * u * t * y + 3 * u * t * t * z + t**3 * w
                        for x, y, z, w in zip(a, b, c, f)
                    )
                )
    if weight:
        return LineString(pts).buffer(
            weight / 2, cap_style="round", join_style="round", quad_segs=3
        )
    return Polygon(pts).buffer(0)


def mirror(shape):
    return shape.union(scale(shape, xfact=-1, origin=(0, 0)))


def star(x, y, r, h):
    return Polygon(
        [
            (x - r, y),
            (x - 0.16 * r, y - 0.2 * h),
            (x, y - h),
            (x + 0.16 * r, y - 0.2 * h),
            (x + r, y),
            (x + 0.16 * r, y + 0.2 * h),
            (x, y + h),
            (x - 0.16 * r, y + 0.2 * h),
        ]
    )


def disc(x, y, r):
    return Point(x, y).buffer(r, quad_segs=24)


def ring(x, y, r, w):
    return disc(x, y, r) - disc(x, y, r - w)


def wing():
    # A high hooked elbow branches into four long fingers. Gaps between
    # the spars form torn, scalloped panels rather than a solid silhouette.
    spar = path(
        "87 223 C135 190 195 82 284 51 L269 38 303 40 C322 30 341 25 351 8 L347 35 C415 57 471 123 500 219 C463 148 424 108 383 91 C431 132 459 196 472 255 C427 157 363 96 324 88 C249 87 185 192 140 234 L111 249 Z"
    )
    spar -= union_all(
        [
            path("126 207 C214 99 260 72 307 62 C243 86 207 122 126 207"),
            path("175 159 C213 103 266 65 296 57 C257 77 217 111 175 159"),
            path("354 51 C407 73 445 115 464 147 C432 105 388 74 354 65 Z"),
            path("341 71 C390 81 434 154 448 187 C412 125 379 98 341 71"),
            path("310 54 L332 42 339 49 327 66 315 66 Z"),
            path("292 83 L285 101 278 89 Z"),
        ]
    )
    shapes = [spar, star(326, 54, 5, 8)]
    # Elongated phalanges with narrow cutouts.
    for outer, vein in [
        (
            "333 76 C380 128 415 233 440 328 C390 222 357 140 319 86 Z",
            "345 104 C381 160 403 230 420 271 C388 207 366 144 345 104",
        ),
        (
            "316 79 C311 166 348 257 354 352 C323 271 285 151 305 81 Z",
            "310 105 C300 151 326 246 342 297 C328 226 313 175 310 105",
        ),
        (
            "303 81 C255 139 250 236 221 332 C230 243 224 176 279 94 Z",
            "274 123 C244 177 241 230 234 268 C248 214 250 165 274 123",
        ),
        (
            "282 94 C203 163 207 230 137 295 C182 221 179 186 247 113 Z",
            "235 139 C190 207 192 222 166 253 C202 215 208 176 235 139",
        ),
    ]:
        shapes.append(path(outer) - path(vein))
    # Tattered membrane panels. Their negative spaces fan out from the joint.
    for contour, ox, oy, ends in [
        (
            "204 194 C231 140 263 112 283 99 C250 150 234 191 230 266 L224 248 219 251 222 224 214 244 212 224 202 227 201 217 190 228 Z",
            265,
            121,
            [(199, 216), (209, 220), (220, 232), (227, 240)],
        ),
        (
            "249 230 C259 173 278 128 297 112 C286 170 306 225 325 283 L309 253 302 256 300 241 299 260 289 241 277 240 266 254 269 232 254 246 241 279 Z",
            290,
            134,
            [
                (248, 255),
                (263, 240),
                (274, 225),
                (286, 228),
                (296, 230),
                (303, 230),
                (311, 253),
            ],
        ),
        (
            "326 112 C365 165 385 227 411 279 L388 249 382 253 366 219 368 247 356 240 344 260 345 241 337 259 C333 202 315 149 326 112",
            330,
            128,
            [(341, 248), (346, 223), (353, 221), (363, 228), (378, 239), (394, 257)],
        ),
        (
            "372 111 C433 154 458 257 483 300 L469 289 454 258 453 270 441 252 431 262 C417 208 398 152 372 111",
            398,
            151,
            [(433, 256), (437, 234), (446, 242), (458, 251)],
        ),
    ]:
        cuts = []
        for i, (x, y) in enumerate(ends):
            w = 2 + i % 3
            cuts.append(
                Polygon([(ox + i * 0.7, oy + i * 3), (x - w, y + 12), (x + w, y + 12)])
            )
        shapes.append(path(contour) - union_all(cuts))
    for x, y, a in ((186, 133, 1), (231, 89, 1), (370, 53, -1), (410, 83, -1)):
        shapes.append(
            translate(scale(path("0 0 L-6 -34 17 -10 Z"), xfact=a, origin=(0, 0)), x, y)
        )
    for x, y in (
        (304, 296),
        (286, 271),
        (382, 275),
        (251, 285),
        (405, 290),
        (215, 268),
        (451, 295),
        (153, 272),
    ):
        shapes.append(path(f"{x} {y} l-2 8 4 -3 Z"))
    # Inner blade roots, with hooked tips at the bottom.
    for i in range(4):
        shapes.append(
            translate(
                path(
                    "111 240 C149 231 167 204 181 185 C167 222 144 245 126 254 L110 253 Z"
                )
                - path("122 244 L151 230 135 244 Z"),
                -i * 6,
                i * 19,
            )
        )
    return union_all(shapes)


def horn():
    outside = path(
        "49 126 C58 81 132 86 149 12 C166 47 147 81 118 106 L119 87 C106 119 85 119 79 139 Z"
    )
    cuts = [
        path("65 111 C94 84 137 84 150 31 C146 77 105 91 65 111"),
        path("118 94 C148 71 152 51 153 38 C154 68 137 83 118 94"),
    ]
    for i in range(9):
        t = i / 9
        x = 71 + 86 * t - 12 * t * t
        y = 113 - 50 * t - 17 * t * t
        cuts.append(
            translate(
                scale(
                    path("0 -17 C-2 -8 10 3 19 5 L14 6 C3 4 -4 -10 0 -17"),
                    xfact=1 - t * 0.5,
                    yfact=1 - t * 0.5,
                    origin=(0, 0),
                ),
                x,
                y,
            )
        )
    return outside - union_all(cuts)


def skull():
    # Sculpt the orbital cavities and the bridge of the snout from one shield.
    skull = path(
        "0 79 L17 103 56 84 51 110 90 97 83 121 126 110 101 145 109 167 88 196 101 218 72 216 57 250 65 267 30 301 0 288 Z"
    )
    cuts = [
        path(
            "14 190 C27 162 81 158 91 139 C85 176 73 199 42 201 L23 195 35 216 13 201 Z"
        ),
        path("37 218 L69 199 49 240 41 229 31 237 Z"),
        path("0 102 L23 123 40 112 20 145 0 179 Z"),
        path("8 236 C14 248 49 230 46 254 L35 273 26 260 19 272 11 257 Z"),
        path("4 201 L12 212 12 227 4 234 Z"),
        path("22 143 L75 117 55 136 29 144 16 167 Z"),
        path("76 135 L107 119 85 144 57 153 Z"),
        path("78 187 L102 159 89 190 73 194 Z"),
        path("24 158 L45 148 13 178 Z"),
        path("51 207 L77 198 63 206 Z"),
        path("81 205 L96 214 70 211 Z"),
        path("2 280 L14 279 39 286 20 285 Z"),
        path("50 256 L56 248 60 266 37 284 Z"),
        path("15 207 L34 221 25 230 Z"),
        path("18 101 L34 107 49 94 43 110 31 115 Z"),
    ]
    for i in range(5):
        cuts.append(translate(path("0 0 L22 -15 5 2 Z"), 43 + 5 * i, 164 - 3 * i))
    # Pupil, cut through an inset eye. Leave the edges dark against the orbit.
    eye = path("27 186 C49 168 69 172 78 160 C69 184 56 194 27 186") - path(
        "50 168 L57 180 53 193 49 181 Z"
    )
    return union_all(
        [
            skull - union_all(cuts),
            eye,
            path("0 118 L12 135 0 158 Z") - path("0 126 L6 136 0 148 Z"),
            path("16 252 L35 247 28 253 20 254 Z"),
            path("34 283 L47 274 34 287 Z"),
        ]
    )


def head():
    shapes = [horn(), skull()]
    # Fin blades, cheek spurs, and a long lower jaw.
    for outer, inner in [
        ("92 121 L166 76 C138 107 140 132 102 145 Z", "108 122 L146 94 121 121 Z"),
        ("101 157 L170 112 126 179 141 174 92 205 Z", "108 168 L152 132 116 180 Z"),
        ("95 189 L169 151 132 199 151 197 99 218 Z", "110 194 L145 173 124 194 Z"),
        ("92 222 L144 210 119 236 132 238 80 261 Z", "94 237 L124 221 104 240 Z"),
        (
            "70 230 L89 220 78 264 100 255 62 317 25 335 46 300 60 287 Z",
            "81 245 L68 289 49 311 75 267 Z",
        ),
        ("0 325 L15 329 55 310 26 351 0 379 Z", "0 345 L36 328 12 350 0 368 Z"),
        ("0 26 L15 76 35 50 29 93 0 80 Z", "0 44 L7 73 0 69 Z"),
    ]:
        shapes.append(path(outer) - path(inner))
    shapes.extend(
        [
            path("32 98 L54 41 60 74 78 58 65 92 56 89 58 79 Z"),
            path("39 301 L34 330 52 286 Z"),
            path("2 289 L8 311 15 290 Z"),
            path("16 292 L20 306 26 294 Z"),
            path("29 294 L29 317 40 288 Z"),
            path("6 329 L10 319 19 326 Z"),
            path("20 325 L28 311 29 325 Z"),
            path("52 324 L98 303 63 344 78 318 Z"),
            path("20 351 L49 336 35 359 36 347 Z"),
        ]
    )
    # Separate the overlapping plates with a narrow dark keyline.
    ink = Polygon()
    for piece in reversed(shapes):
        ink = (ink - piece.buffer(2, quad_segs=2)).union(piece)
    return ink


def dragon():
    face = head()
    wings = wing() - face.buffer(4, quad_segs=3)
    field = face.union(wings)
    halo = union_all(
        [ring(0, 180, 155, 1.2), ring(0, 180, 149, 2), ring(0, 180, 170, 0.9)]
        + [
            LineString(
                [
                    (156 * cos(a * pi / 90), 180 + 156 * sin(a * pi / 90)),
                    (
                        (161 + 6 * (a % 5 == 0)) * cos(a * pi / 90),
                        180 + (161 + 6 * (a % 5 == 0)) * sin(a * pi / 90),
                    ),
                ]
            ).buffer(0.75)
            for a in range(180)
        ]
    )
    field = field.union(halo - field.buffer(8).buffer(-3))
    stars = []
    for x, y, r in [
        (194, 47, 5),
        (215, 26, 2),
        (108, 32, 4),
        (367, 318, 5),
        (194, 304, 5),
        (458, 82, 6),
        (417, 32, 3),
        (472, 124, 2),
        (479, 342, 7),
        (419, 350, 3),
        (247, 347, 5),
        (296, 322, 7),
        (167, 351, 3),
        (92, 365, 2),
    ]:
        stars.append(star(x, y, r, r * 1.8))
    # Small floating embers at the outside edges register each 64-cell band.
    for i in range(12):
        r = (3, 1.5, 2, 1, 4, 1, 2, 1.5, 1, 2, 1, 3)[i]
        stars.append(star(512 - r, 16 + 32 * i + 7 * sin(i * 7), r, r * 1.7))
    return translate(mirror(field.union(union_all(stars))), 512, 0)


def emit(tile, shape, x=0, y=0):
    for piece in get_parts(shape.intersection(box(x, y, x + tile.w, y + 32))):
        if piece.geom_type != "Polygon" or piece.area < 0.005:
            continue
        for ring_, hole in [
            (piece.exterior, False),
            *((h, True) for h in piece.interiors),
        ]:
            tile.shape([(u - x, v - y) for u, v in list(ring_.coords)[:-1]], hole)


def add_art(tile):
    art = dragon().simplify(0.11, preserve_topology=True)
    for row in range(12):
        emit(tile(f"dragon{row}", 64), art, y=row * 32)
    add_scrolls(tile)


def rose():
    """Five aligned lines from a single tracery and acanthus drawing."""
    from shapely.affinity import rotate

    medallion = [
        ring(0, 80, 61, 2.5),
        ring(0, 80, 66, 1.1),
        ring(0, 80, 18, 2),
        star(0, 80, 11, 16),
    ]
    petal = path("0 60 C-10 42 -13 34 0 23 C13 34 10 42 0 60") - path(
        "0 56 C-6 44 -9 36 0 27 C9 36 6 44 0 56"
    )
    for i in range(16):
        medallion.extend(
            rotate(g, i * 22.5, origin=(0, 80))
            for g in (
                petal,
                star(0, 41, 3.5, 8),
                disc(10.5, 27, 2),
                star(0, 10, 3, 9 if i % 2 == 0 else 5),
            )
        )
    vines = [
        path("63 78 C125 -35 214 154 316 65 C363 24 455 114 512 69", 2.5),
        path("72 69 C157 1 201 163 314 78 C372 35 442 126 512 78", 1.25),
        path(
            "66 92 C100 49 176 120 124 144 C91 157 78 113 105 110 C120 108 119 125 110 124",
            2.4,
        ),
        path("92 75 C128 64 164 124 128 142 C146 121 125 91 92 75"),
        path("92 69 C165 26 194 132 158 131 C146 128 148 115 158 117", 1.8),
        path("163 73 C177 17 229 28 212 57 C202 74 183 54 198 48", 2.2),
        path("222 100 C325 136 361 69 328 59 C311 54 300 74 316 78", 2.3),
        path("257 92 C290 45 228 12 221 51 C217 74 246 76 244 57", 2.6),
        path("335 67 C390 41 436 135 381 126 C367 123 371 104 382 111", 1.9),
        path("353 58 C404 -4 467 101 424 92 C407 87 424 70 430 81", 2),
        path("69 65 C84 38 124 25 139 48 C110 35 86 57 69 65"),
        path("63 104 C77 82 86 101 91 92 C72 119 67 105 54 128 C59 113 48 113 63 104"),
        path("137 10 C145 48 183 33 167 61 C164 35 124 49 137 10"),
        path("216 88 C180 81 176 46 189 41 C154 50 177 97 216 88"),
        path(
            "261 61 C271 37 316 66 309 23 C303 39 291 39 277 41 L288 32 C266 34 263 47 261 61"
        ),
        path("262 76 C276 55 286 72 310 46 C297 76 283 57 262 76"),
        path("213 106 C247 119 250 160 281 129 C259 144 263 108 213 106"),
        path("289 119 C337 112 323 146 348 143 C330 138 354 94 289 119"),
        path("310 51 C335 20 363 40 378 15 C374 47 340 31 310 51"),
        path("370 88 C321 66 349 144 317 107 C342 120 323 54 370 88"),
        path("397 71 C429 59 388 25 387 64 C381 18 448 50 397 71"),
        path("391 89 C457 111 434 150 462 125 C440 134 466 99 391 89"),
        path("409 49 C449 14 466 64 490 28 C485 78 432 26 409 49"),
        path("430 59 C460 57 459 83 490 66 C450 98 456 66 430 59"),
    ]
    for x, y, r in (
        (104, 19, 5),
        (196, 15, 3),
        (225, 23, 6),
        (168, 145, 5),
        (315, 144, 4),
        (363, 27, 4),
        (401, 139, 6),
        (457, 24, 4),
        (477, 122, 7),
        (74, 28, 4),
    ):
        vines.append(star(x, y, r, 2 * r))
    for x, y in (
        (110, 124),
        (158, 117),
        (198, 48),
        (316, 78),
        (244, 57),
        (382, 111),
        (430, 81),
    ):
        vines.append(disc(x, y, 4))
    # The small pointed terminals extend to the same width on every row.
    for i in range(5):
        vines.append(star(504, 16 + 32 * i, 8, 12 if i % 2 == 0 else 6))
    return translate(union_all(medallion + [mirror(union_all(vines))]), 512, 0)


def scroll_half():
    # The full length sweeps from the central rosette to the finial in one curve.
    stems = [
        path("0 16 C55 -18 122 50 218 16 C320 -20 391 53 512 16", 2.2),
        path("0 16 C62 51 111 -17 218 16 C335 52 391 -20 512 16", 1.1),
        path("21 19 C60 -11 127 26 75 29 C58 29 56 16 70 18", 1.6),
        path("145 10 C165 25 127 38 119 23 C117 18 128 14 132 20", 1.9),
        path("231 17 C262 33 332 37 319 18 C315 11 304 13 301 18", 1.6),
        path("373 24 C438 8 390 -8 372 7 C359 18 379 18 382 13", 1.8),
        path("41 20 C55 11 60 14 83 10 C65 8 45 9 41 20"),
        path("80 12 C100 4 115 5 111 20 C105 9 92 16 80 12"),
        path("172 8 C200 -2 218 15 251 2 C231 21 184 7 172 8"),
        path("184 25 C224 7 242 24 260 30 C235 27 200 16 184 25"),
        path("273 13 C281 30 303 26 322 31 C291 33 275 27 273 13"),
        path("319 9 C349 7 356 19 361 26 C342 12 330 17 319 9"),
        path("410 11 C428 -4 461 16 477 7 C458 25 432 4 410 11"),
        path("413 22 C442 12 461 26 479 23 C455 38 437 11 413 22"),
        star(504, 16, 8, 6),
    ]
    for x, y in ((70, 18), (132, 20), (301, 18), (382, 13)):
        stems.append(disc(x, y, 2.9))
    for x, y in ((152, 16), (337, 15), (397, 27), (275, 8)):
        stems.append(star(x, y, 5, 5))
    return union_all(stems).intersection(box(0, 0, 512, 32))


def add_scrolls(tile):
    art = rose().simplify(0.1)
    for row in range(5):
        emit(tile(f"rose{row}", 64), art, y=row * 32)
    half = scroll_half()
    focus = union_all([ring(0, 16, 14, 1.8), star(0, 16, 9, 11)])

    def flank(n):
        # Short bands use a cropped branch so leaf veins stay legible.
        end = n * 16
        start = max(0, 512 - end)
        piece = (
            translate(half, -start, 0)
            if start
            else scale(half, xfact=end / 512, origin=(0, 0))
        )
        piece = piece.intersection(box(13, 0, end, 32))
        if start:
            piece = piece.union(box(12, 15, end - 6, 17))
        return piece.union(focus).intersection(box(0, 0, end, 32)).simplify(0.13)

    for n in range(4, 65):
        band = translate(mirror(flank(n / 2)), n * 8, 0)
        emit(tile(f"scroll{n}", n), band)
    for n in range(32, 40):
        shape = flank(n)
        emit(tile(f"east{n}", n), shape)
        emit(
            tile(f"west{n}", n),
            translate(scale(shape, xfact=-1, origin=(0, 0)), n * 16, 0),
        )
