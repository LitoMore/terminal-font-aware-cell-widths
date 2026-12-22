"""Original wide glyphs for Starfall and Loom. Coordinates use 16 by 32 cells."""

from engraving import disc, emit, mirror, path, ring, star
from shapely import box, union_all
from shapely.affinity import rotate, scale, translate


def turbine(x, y, r):
    """An intake with twisted blades and a bolted rim."""
    parts = [ring(0, 0, 70, 5), ring(0, 0, 61, 1.8), ring(0, 0, 24, 4), disc(0, 0, 14)]
    blade = path("2 -28 C18 -37 15 -50 7 -57 L-6 -57 C4 -49 8 -40 -4 -28 Z")
    for i in range(12):
        parts.extend(
            [
                rotate(blade, 30 * i, origin=(0, 0)),
                rotate(box(-3, -67, 3, -63), 30 * i, origin=(0, 0)),
            ]
        )
    return translate(scale(union_all(parts), r / 70, r / 70, origin=(0, 0)), x, y)


def mecha():
    # The half drawing runs from the center of the helmet to the starboard pod.
    # Deep cutaways separate the visor, the cheek guards and the jaw actuators.
    parts = [
        path("0 16 L22 16 36 75 18 115 0 139 Z") - path("0 28 L12 28 21 71 0 112 Z"),
        path("0 38 L6 38 10 64 0 83 Z"),
        path("30 23 L75 45 97 79 45 100 55 75 Z") - path("49 47 L72 56 82 72 60 60 Z"),
        path("12 133 L48 102 112 80 201 5 156 89 38 151 0 186 0 149 Z")
        - path("53 128 L147 78 181 34 137 70 Z"),
        path("87 119 L156 93 139 113 82 141 26 161 Z")
        - path("93 126 L141 103 128 114 Z"),
        path("0 194 L27 168 102 138 88 169 35 192 0 233 Z")
        - path("17 190 L91 146 74 165 30 186 Z"),
        path("26 207 L84 175 63 201 37 212 Z"),
        path("105 145 L143 121 127 216 79 268 77 225 98 199 Z")
        - path("115 154 L131 142 115 209 92 232 110 195 Z"),
        path("24 224 L91 191 78 217 45 240 36 275 11 249 Z")
        - path("27 231 L73 207 39 235 32 251 Z"),
        path("0 245 L15 222 12 247 37 280 33 312 0 336 Z")
        - path("0 273 L25 289 23 305 0 317 Z")
        - union_all([box(4, 248, 8, 264), box(12, 255, 16, 269)]),
        path("0 287 L14 295 0 307 Z"),
        path("44 247 L66 232 74 278 45 307 Z")
        - union_all(
            [path(f"44 {i} l24 -17 1 6 -24 17 Z") for i in range(260, 295, 11)]
        ),
        path("88 267 L157 194 145 256 96 305 54 320 Z")
        - path("103 268 L142 226 129 253 95 286 Z"),
        path("0 346 L90 313 56 359 0 381 Z") - path("0 359 L61 337 46 351 0 369 Z"),
        path("63 360 L106 308 151 269 145 293 Z"),
        path("150 122 L175 83 189 91 180 180 135 228 Z") - box(156, 138, 169, 177),
        box(159, 144, 166, 166),
        ring(163, 122, 8, 3),
        path("174 77 L212 1 204 59 190 84 Z"),
    ]
    # Recessed power lines and the collar behind the mask.
    for offset in range(0, 35, 11):
        parts.append(
            translate(path("90 337 C170 324 181 221 263 208", 4), offset, offset * 0.65)
            - disc(310, 179, 78)
        )
    for i in range(7):
        parts.append(
            translate(path("0 0 L6 -6 29 10 24 16 Z"), 148 + 9 * i, 307 - 10 * i)
        )
    # Layered shoulder plates and paired railguns.
    parts.extend(
        [
            path("190 144 L203 85 237 52 339 36 376 54 459 39 404 90 272 98 229 142 Z")
            - union_all(
                [
                    path("212 106 L243 62 333 46 253 72 Z"),
                    path("276 84 L423 56 396 77 Z"),
                    *[
                        path(f"{x} 91 l13 -23 8 0 -13 23 Z")
                        for x in range(245, 289, 13)
                    ],
                ]
            ),
            path("218 66 L228 38 319 19 341 28 234 46 Z"),
            path("183 188 L237 107 281 102 229 141 215 203 179 251 Z")
            - path("193 193 L225 148 209 190 Z"),
            path("226 210 L243 140 289 103 349 99 391 136 396 204 361 248 284 261 Z")
            - disc(310, 179, 76),
            turbine(310, 179, 70),
            path("362 97 L425 89 484 154 474 182 406 201 397 128 Z")
            - union_all(
                [
                    path("395 105 L417 101 458 145 413 119 Z"),
                    *[
                        path(f"408 {y} l51 -10 3 7 -51 10 Z")
                        for y in (146, 159, 172, 185)
                    ],
                ]
            ),
            path("426 80 L461 51 499 138 481 139 Z"),
            path("407 213 L467 194 477 204 438 232 389 235 Z"),
            path("225 221 L273 266 337 259 316 303 235 319 203 277 Z")
            - path("238 248 L264 272 319 267 310 280 252 290 Z"),
            path("222 303 L246 329 314 313 302 333 225 352 210 326 Z"),
            path("350 269 L374 244 430 240 452 257 436 309 345 336 328 315 Z")
            - path("360 275 L385 252 425 251 437 260 426 300 358 318 342 307 Z"),
            turbine(385, 284, 27),
            path("335 342 L433 317 419 345 363 368 Z")
            - path("360 343 L417 331 411 339 369 356 Z"),
            path("237 357 L303 342 290 358 230 376 Z"),
            path("180 323 L200 298 191 345 163 372 Z"),
        ]
    )
    for x, y in [
        (222, 124),
        (221, 275),
        (390, 68),
        (447, 210),
        (470, 150),
        (136, 128),
        (256, 309),
        (367, 348),
    ]:
        parts.append(disc(x, y, 3.3))
    for i in range(5):
        parts.append(
            translate(path("0 0 l8 -2 -9 19 -8 2 Z"), 264 + 10 * i, 271 - 1.6 * i)
        )
    # Fine rangefinder scale on the edges of the targeting display.
    for y in range(0, 384, 32):
        parts.extend((box(502, y + 13, 512, y + 16), box(507, y + 28, 512, y + 30)))
    parts.extend(
        [
            path("512 42 L512 5 462 5 462 9 508 9 508 42 Z"),
            path("512 342 L512 379 462 379 462 375 508 375 508 342 Z"),
            path("512 180 L500 192 512 204 Z"),
        ]
    )
    return translate(mirror(union_all(parts)), 512, 0)


def heart(x, y, r):
    half = path("0 -6 C5 -14 15 -9 12 -1 C10 5 4 8 0 13 Z")
    return translate(scale(mirror(half), r / 12, r / 12, origin=(0, 0)), x, y)


def candy():
    """A heart-shaped lock, ribbon wings, pearl chains and an orbital ring."""
    lock = heart(0, 74, 59)
    wing = path(
        "68 62 C141 63 179 48 226 10 C226 40 207 61 163 68 C179 71 192 68 207 63 C199 87 167 95 135 89 C143 95 153 99 167 101 C142 119 106 108 78 84 L66 84 Z"
    )
    wing -= union_all(
        [
            path("81 70 C138 67 181 53 213 30 C188 62 130 70 81 70"),
            path("107 77 C129 81 174 83 192 73 C174 88 134 87 107 77"),
            path("97 82 C109 95 137 102 149 102 C132 108 106 96 97 82"),
        ]
    )
    bow = path("319 77 C282 42 254 40 266 74 C251 102 286 98 319 77 Z") - path(
        "307 77 C264 51 268 79 276 84 C282 75 293 75 307 77"
    )
    bow = bow.union(scale(bow, xfact=-1, origin=(325, 77)))
    tail = path(
        "321 84 C312 131 282 97 243 128 L261 126 258 141 C280 115 307 143 321 84"
    )
    parts = [
        wing,
        bow,
        disc(325, 77, 7),
        tail,
        scale(tail, xfact=-1, origin=(325, 77)),
        path("377 70 C438 62 439 14 496 50 C450 38 457 96 377 70")
        - path("383 70 C428 72 454 36 465 43 C442 46 423 79 383 70"),
        path("366 95 C413 79 461 148 482 88 C476 163 395 84 366 95"),
        path("37 115 C113 143 222 103 261 78", 2),
        path("0 12 L0 4", 2),
        star(127, 26, 13, 25),
        star(147, 14, 5, 8),
        star(72, 36, 8, 14),
        star(248, 41, 10, 20),
        star(325, 22, 16, 22),
        star(405, 30, 8, 15),
        star(438, 93, 9, 17),
        star(95, 134, 11, 17),
        star(423, 134, 9, 18),
        star(493, 75, 13, 20),
        heart(323, 140, 10),
        heart(191, 140, 10),
        box(322, 91, 324, 134),
        box(190, 102, 192, 134),
        heart(376, 34, 8),
        heart(286, 24, 7),
    ]
    for i in range(19):
        t = i / 18
        parts.append(
            disc(80 + 179 * t, 112 + 133 * t * (1 - t) - 40 * t, 2.6 if i % 2 else 3.8)
        )
    for i, r in enumerate((10, 6, 5, 6, 10)):
        parts.append(star(510 - r, i * 32 + 16, r + 4, r * 1.4))
    orbit = rotate(
        scale(ring(0, 80, 129, 6), yfact=0.18, origin=(0, 80)), -16, origin=(0, 80)
    )
    front = orbit & rotate(box(-140, 80, 140, 120), -16, origin=(0, 80))
    gloss = mirror(path("6 56 C29 19 67 50 43 75 C52 45 24 40 6 56"))
    lock = (lock - lock.buffer(-4)) | (
        lock.buffer(-8) - gloss - star(31, 73, 11, 17) - star(-27, 62, 5, 9)
    )
    return translate(
        (
            (mirror(union_all(parts)) - orbit.buffer(3))
            | (orbit - heart(0, 74, 62))
            | (lock - front.buffer(3))
            | front
        ),
        512,
        0,
    )


def circuit():
    """A hexagonal power core with branching PCB tracks and contact pads."""
    frame = mirror(path("0 4 L44 4 87 80 44 156 0 156 Z"))
    core = frame - frame.buffer(-4)
    core |= frame.buffer(-9) - frame.buffer(-16)
    core |= path("9 28 L-34 89 -5 89 -17 135 33 67 4 67 Z")
    parts = [ring(0, 80, 45, 2), box(87, 78, 512, 82)]
    for side in (1, -1):
        for i in range(5):
            y = 73 - i * 9
            x = 118 + i * 34
            end = 483 - i * 18
            line = path(
                f"88 {y} L{x} {y} {x + 36} {y - 36} {x + 108} {y - 36} {x + 138} {y - 6} {end} {y - 6}",
                3 if i != 2 else 6,
            )
            track = union_all(
                [line, ring(end + 5, y - 6, 5, 2), box(end + 15, y - 7.5, 512, y - 4.5)]
            )
            parts.append(scale(track, yfact=side, origin=(0, 80)))
        for x in (84, 210, 344, 396, 478):
            chip = box(x - 15, 8, x + 15, 24) - box(x - 10, 12, x + 10, 20)
            for j in range(-2, 3):
                chip |= box(x + j * 6 - 1.4, 4, x + j * 6 + 1.4, 28)
            parts.append(scale(chip, yfact=side, origin=(0, 80)))
        for i in range(5):
            parts.append(
                scale(
                    path(f"{106 + i * 12} 8 l7 0 -9 16 -7 0 Z"),
                    yfact=side,
                    origin=(0, 80),
                )
            )
        for i in range(3):
            parts.append(
                scale(box(490, 7 + i * 9, 512, 11 + i * 9), yfact=side, origin=(0, 80))
            )
    return translate(
        core | (mirror(union_all(parts)) - (frame.buffer(2) - frame.buffer(-16))),
        512,
        0,
    )


def candy_trim(w):
    parts = [heart(0, 15, 12), star(w - 8, 16, 9, 14), box(w - 4, 14, w, 18)]
    count = max(1, round((w - 14) / 95))
    pitch = (w - 14) / count
    for i in range(count):
        x = 13 + i * pitch
        for sign in (-1, 1):
            h = sign * min(17, pitch * 0.22)
            parts.append(
                path(f"{x} 16 c{pitch * 0.28} {h} {pitch * 0.72} {h} {pitch} 0", 2.2)
            )
        if pitch > 44:
            parts.extend(
                [
                    star(x + pitch * 0.5, 16, 10, 10),
                    disc(x + pitch * 0.25, 16, 2),
                    disc(x + pitch * 0.75, 16, 2),
                ]
            )
    return union_all(parts) & box(0, 0, w, 32)


def circuit_trim(w):
    parts = [
        path("0 3 L10 3 18 16 10 29 0 29 Z") - disc(0, 16, 8),
        disc(0, 16, 4),
        box(16, 14, w, 18),
    ]
    for sign in (-1, 1):
        track = path(f"16 10 L22 4 {w - 12} 4 {w - 6} 10 {w} 10", 2.6)
        for x in range(40, int(w) - 17, 78):
            track = track - disc(x, 5, 6) | ring(x, 5, 5, 2)
            for i in (10, 17, 24):
                if x + i < w - 11:
                    track |= path(f"{x + i} 3 l4 0 -5 8 -4 0 Z")
        parts.append(scale(track, yfact=sign, origin=(0, 16)))
    return union_all(parts) & box(0, 0, w, 32)


def add_neon(tile):
    for prefix, height, drawing in (
        ("mech", 12, mecha),
        ("candy", 5, candy),
        ("circuit", 5, circuit),
    ):
        art = drawing().simplify(0.11, preserve_topology=True)
        for row in range(height):
            emit(tile(f"{prefix}{row}", 64), art, y=row * 32)
    # Each long border shares the same center cut, even for unequal halves.
    for prefix, draw in (("candy", candy_trim), ("circuit", circuit_trim)):
        for n in range(4, 65):
            emit(
                tile(f"{prefix}scroll{n}", n), translate(mirror(draw(n * 8)), n * 8, 0)
            )
        for n in range(32, 40):
            half = draw(n * 16)
            emit(
                tile(f"{prefix}west{n}", n),
                translate(scale(half, xfact=-1, origin=(0, 0)), n * 16, 0),
            )
            emit(tile(f"{prefix}east{n}", n), half)
