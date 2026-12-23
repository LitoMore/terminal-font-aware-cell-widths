"""Interactive terminal specimens. The only drawing primitives are text and SGR colors."""

import itertools
import json
import os
import sys
from pathlib import Path

GRID = json.loads(Path(__file__).with_name("grid.json").read_text())
CHARS = {name: chr(cp) for name, (cp, n) in GRID.items()}
WIDTHS = {chr(cp): n for cp, n in GRID.values()}
W, H = 84, 27
PAGES = ("powerlevel10k", "borders", "agents", "game", "player")
INK = "eff5ff"
MUTED = "94a1bc"
MINT = "56f1c4"
BLUE = "77bcff"
HONEY = "ffcf7c"
PINK = "ff829c"
VIOLET = "bd9aff"


def width(text):
    return sum(WIDTHS.get(c, 1) for c in text)


def pieces(n, style="rule"):
    if n < 0:
        raise ValueError(n)
    parts = []
    for size in (32, 16, 8, 4, 2, 1):
        count, n = divmod(n, size)
        parts.extend([f"{style}{size}"] * count)
    return parts


def trim(n):
    """Keep both ends mirrored, placing an odd or even jewel on the axis."""
    if n < 4:
        raise ValueError(n)
    middle = 3 + (n - 5) % 8 if n >= 5 else 2
    side = pieces((n - middle - 2) // 2, "vine")
    return ["left", *side, f"jewel{middle}", *reversed(side), "right"]


def join(parts):
    return "".join(CHARS[p] for p in parts)


def rule(n, style="rule"):
    return join(pieces(n, style))


def color(hexcode):
    return ";".join(str(v) for v in bytes.fromhex(hexcode))


class Page:
    def __init__(self, cols, rows, bg):
        self.bg = bg
        self.dx = (cols - W) // 2
        self.dy = (rows - H) // 2
        self.out = [f"\033[0;48;2;{color(bg)}m\033[2J"]

    def put(self, x, y, text, fg=INK, bg=None, bold=False):
        if not (0 <= x and x + width(text) <= W and 0 <= y < H):
            raise ValueError((x, y, text, width(text)))
        self.out.append(
            f"\033[{1 + y + self.dy};{1 + x + self.dx}H\033[{1 if bold else 22};38;2;{color(fg)};48;2;{color(bg or self.bg)}m{text}"
        )

    def tile(self, x, y, name, fg=INK, bg=None):
        self.put(x, y, CHARS[name], fg, bg)

    def center(self, y, text, fg=INK, bg=None):
        self.put((W - width(text)) // 2, y, text, fg, bg)

    def footer(self, active, accent):
        for i, (start, name) in enumerate(zip((2, 22, 36, 49, 60), PAGES, strict=True)):
            self.put(
                start,
                26,
                f" {i + 1}  {name.capitalize()} ",
                self.bg if active == name else MUTED,
                accent if active == name else self.bg,
            )
        self.put(75, 26, "Q  Exit", MUTED)

    def result(self):
        return "".join(self.out) + "\033[0m"


# Reference widths for a 22 px cell at 36 px. Kitty can report other spans.
UBUNTU, FOLDER, GITHUB, BRANCH, TIMER, CLOCK, GO = (
    "\uf652\uf07c\uf113\uf126\uf252\uf017\uee86"
)
PROMPT_FRAME = "777777"
PROMPT_WIDTHS = {UBUNTU: 2, FOLDER: 3, GITHUB: 2, BRANCH: 2, TIMER: 2, CLOCK: 2, GO: 5}


def powerlevel10k_lines(go, line):
    """Share the text and colors of both prompt halves with the web exporter."""
    white, frame, gray = "ffffff", PROMPT_FRAME, "303030"
    path, branch = ("~/api", "main") if go else ("~/src", "master")
    detail = f"{GO} v1.26.0" if go else f"took 5s {TIMER}"
    repo = f"on {GITHUB} {BRANCH} {branch}"
    cursor = (" ", white, white)
    arrow = ("❯ ", "87d700")

    blue, green, gold, teal = "00afff", "87d700", "afaf5f", "5fafaf"
    directory = (path, blue, None, True)
    line(3, [directory, (" " + branch + " ", green), arrow, cursor], [("5s", gold)])
    line(
        5,
        [
            (UBUNTU + " ", white),
            (FOLDER + " ", blue),
            directory,
            (" on ", white),
            (f"{GITHUB} {BRANCH} {branch}", green),
        ],
        ([(detail, teal)] if go else [("took ", white), (TIMER + " 5s", gold)])
        + [(" at ", white), (CLOCK + " 16:23:42", teal)],
    )
    line(6, [arrow, cursor])

    line(
        11,
        [
            (" " + path + " ", blue, gray, True),
            ("\ue0b1", MUTED, gray),
            (" " + branch + " ", green, gray),
            ("\ue0b0 ", gray),
            cursor,
        ],
        [("\ue0b2", gray), (" 5s ", gold, gray)],
    )
    line(
        13,
        [
            ("╭─", frame),
            ("░▒▓", gray),
            (" " + UBUNTU, white, gray),
            ("╱", MUTED, gray),
            (f"{FOLDER} {path} ", blue, gray),
            ("╱ on ", MUTED, gray),
            (f"{GITHUB} {BRANCH} {branch} ", green, gray),
            ("▓▒░", gray),
        ],
        [
            ("░▒▓", gray),
            (" " + detail, teal if go else gold, gray),
            ("╱ at ", MUTED, gray),
            (f"16:23:42 {CLOCK} ", teal, gray),
            ("▓▒░", gray),
            ("─╮", frame),
        ],
        "·",
        2,
    )
    line(14, [("╰─ ", frame), cursor], [("─╯", frame)], margin=2)

    blue, green, gold, light, dark = "3465a4", "4e9a06", "c4a000", "d3d7cf", "202828"
    line(
        19,
        [
            (" " + path + " ", white, blue, True),
            ("\ue0b0", blue, green),
            (" " + branch + " ", dark, green),
            ("\ue0b0 ", green),
            cursor,
        ],
        [("\ue0b2", gold), (" 5s ", dark, gold)],
    )
    line(
        21,
        [
            ("\ue0ba", light),
            (f" {UBUNTU} ", dark, light),
            ("\ue0bc", light, blue),
            (f" {FOLDER} {path} ", white, blue),
            ("\ue0bc", blue, green),
            (" " + repo + " ", dark, green),
            ("\ue0bc", green),
        ],
        [
            ("\ue0ba", gold),
            (" " + detail + " ", dark, gold),
            ("\ue0ba", light, gold),
            (f" at 16:23:42 {CLOCK} ", dark, light),
            ("\ue0bc", light),
            ("─╮", frame),
        ],
        "─",
        3,
    )
    line(22, [arrow, cursor], [("─╯", frame)], margin=3)


def powerlevel10k(p, go, widths):
    """Lay out both sides of the three sample prompts in terminal columns."""

    def line(y, left, right=(), fill=" ", margin=5):
        def span(text):
            return sum(widths.get(c, 1) for c in text)

        def write(x, runs):
            for text, *style in runs:
                p.put(x, y, text, *style)
                x += span(text)
            return x

        # As in a shell, omit the right prompt if the two sides would collide.
        end = write(margin, left)
        start = W - margin - sum(span(run[0]) for run in right)
        if right and start > end:
            if fill != " ":
                p.put(end, y, fill * (start - end), PROMPT_FRAME)
            write(start, right)

    for y, name in ((1, "Lean"), (9, "Classic"), (17, "Rainbow")):
        p.center(y, name + " Style", "ffffff")
    powerlevel10k_lines(go, line)
    p.put(3, 24, "[ T ] Switch project", MUTED)
    label, icon = ("Go", GO) if go else ("Folder", FOLDER)
    p.put(48, 24, f"{label}   U+{ord(icon):04X}   /   {widths[icon]} columns", MINT)
    p.footer("powerlevel10k", MINT)


STYLES = ("Candy", "Circuit", "Gothic", "Modular")


def scroll(n, style="Gothic"):
    """Choose one engraving, join two halves, or assemble modular pieces."""
    if not 4 <= n <= 78:
        raise ValueError(n)
    if style == "Modular":
        return trim(n)
    prefix = style.lower() if style in ("Candy", "Circuit") else ""
    if n <= 64:
        return [f"{prefix}scroll{n}"]
    return [f"{prefix}west{n // 2}", f"{prefix}east{n - n // 2}"]


def loom(p, n, style):
    prefix, title, shades = {
        "Candy": (
            "candy",
            "CANDY ORBIT",
            ("c397ff", "f6abfa", "ffcfed", "ff93d1", "ff73b6"),
        ),
        "Circuit": (
            "circuit",
            "POWER BUS",
            ("4299f8", "51dfff", "adffef", "52ffc3", "24cba3"),
        ),
    }.get(
        style,
        ("rose", "ROSE WINDOW", ("d79461", "ffc97b", "ffe7a3", "ffc97b", "d79461")),
    )
    accent = shades[3]
    p.tile(3, 1, "LOOM", accent)
    p.put(15, 1, "Ornament Grid", INK)
    p.put(62, 1, "02  /  Border lab", accent)
    for i, shade in enumerate(shades):
        p.tile(10, 3 + i, f"{prefix}{i}", shade)
    p.center(8, f"{title}     /     64 columns wide     /     5 characters", MUTED)
    p.put(3, 10, "SPAN", MUTED)
    p.put(12, 10, "BORDER", MUTED)
    p.put(73, 10, "GLYPHS", MUTED)
    for i, size in enumerate((11, 23, 64, 65, 66)):
        y = 11 + i
        parts = scroll(size, style)
        p.put(3, y, f"{size:2} cols", INK)
        p.put(12, y, join(parts), shades[i])
        p.put(79, y, str(len(parts)), MUTED)
    p.put(3, 17, " LIVE ", p.bg, accent)
    p.put(11, 17, f"{n} columns", accent)
    p.put(31, 17, f"[ T ] Style  {style}", INK)
    p.put(60, 17, "[ - ]   [ + ]  Size", INK)
    parts = scroll(n, style)
    p.center(19, join(parts), accent)
    x = (W - n) // 2
    for i, part in enumerate(parts):
        fg = (shades[1], shades[3], MINT, PINK, accent)[i % 5]
        cp, cells = GRID[part]
        label = f"U+{cp:04X}   /   {cells} cells" if cells >= 21 else str(cells)
        p.put(x, 20, label.center(cells), p.bg, fg)
        x += cells
    formula = " + ".join(str(GRID[t][1]) for t in parts)
    p.center(22, (formula + " = " if len(parts) > 1 else "") + f"{n} columns", INK)
    p.center(
        23,
        "Select the entire stroke. Copy "
        + ("one character." if len(parts) == 1 else f"{len(parts)} characters."),
        MUTED,
    )
    p.footer("borders", accent)


def table_stops(span):
    # Minimum content widths plus gutters and one separator per column.
    if not 64 <= span <= 78:
        raise ValueError(span)
    extra = span - 64
    start = (W - span) // 2
    return tuple(
        start + offset + extra * weight // 14
        for offset, weight in ((0, 0), (13, 3), (32, 9), (45, 11), (55, 12), (63, 14))
    )


def agents(p, focus, span):
    navy = "0c1520"
    ocean = "102b33"
    dim = "437084"
    p.tile(3, 1, "relay", MINT)
    p.tile(7, 1, "RELAY", INK)
    p.put(21, 1, "/  Agent console", MUTED)
    p.put(64, 1, "RUN  0248", MINT)
    p.put(74, 1, " DEMO ", p.bg, MINT)
    p.put(3, 3, "$ ", MINT)
    p.put(5, 3, "relay run", INK)
    p.put(16, 3, '"Prepare the release candidate"', BLUE)
    p.put(67, 3, "branch", MUTED)
    p.put(74, 3, "main", INK)
    stops = table_stops(span)

    def edge(y, left, middle, right):
        p.tile(stops[0], y, left, MINT)
        for a, b in itertools.pairwise(stops):
            p.put(a + 1, y, rule(b - a - 1), dim)
            p.tile(b, y, middle if b != stops[-1] else right, MINT)

    def rails(y, bg):
        p.put(stops[0] + 1, y, " " * (span - 2), INK, bg)
        for x in stops:
            p.put(x, y, "│", dim, bg)

    edge(5, "nw", "tee", "ne")
    rails(6, navy)
    for x, label in zip(stops, ("AGENT", "TASK", "ACTIVITY", "STATE", "TIME")):
        p.put(x + 2, 6, label, MUTED, navy)
    edge(7, "west", "cross", "east")
    data = [
        (
            "stack",
            "Scout",
            "Map dependencies",
            "Done",
            "0:08",
            "18 packages indexed. No missing imports.",
        ),
        (
            "code",
            "Builder",
            "Compile binaries",
            "Done",
            "0:21",
            "Built arm64 and x86_64 artifacts.",
        ),
        (
            "scan",
            "Auditor",
            "Check signatures",
            "Done",
            "0:12",
            "All four checksums match the manifest.",
        ),
        (
            "flight",
            "Pilot",
            "Run smoke tests",
            "Active",
            "0:16",
            "22 of 28 scenarios passed. Running the next batch.",
        ),
    ]
    for i, (icon, name, task, state, elapsed, log) in enumerate(data):
        y = 8 + i * 2
        bg = ocean if focus == i else navy
        rails(y, bg)
        fg = (BLUE, VIOLET, MINT, HONEY)[i]
        p.tile(stops[0] + 2, y, icon, fg, bg)
        p.put(stops[0] + 5, y, name, INK, bg)
        p.put(stops[1] + 2, y, task, INK, bg)
        p.tile(stops[2] + (stops[3] - stops[2] - 9) // 2, y, "trace" + str(i), fg, bg)
        p.put(stops[3] + 2, y, state, MINT if i < 3 else HONEY, bg)
        p.put(stops[4] + 2, y, elapsed, INK, bg)
        if i < 3:
            edge(y + 1, "west", "cross", "east")
    edge(15, "sw", "base", "se")
    p.put(3, 17, "PIPELINE", MUTED)
    p.put(14, 17, CHARS["step"] * 51, MINT)
    p.put(65, 17, CHARS["empty"] * 9, dim)
    p.put(76, 17, "85%", MINT)
    p.put(3, 19, " " + data[focus][1].upper() + " ", p.bg, MINT)
    p.put(14, 19, data[focus][-1], INK)
    p.put(3, 21, rule(78, "wire"), dim)
    p.put(3, 23, "[ Up / Down ]  Inspect agent", BLUE)
    p.put(39, 23, f"[ - / + ]  Table width   {span} columns", MUTED)
    p.footer("agents", MINT)


ENGINE_STATES = ("ONLINE", "DAMAGED", "OFFLINE")
ENGINE_ROWS = range(5, 11)


def carrier_row(row, engine, flash=False):
    """The top is fixed. Below it, only the engine and reactor can change."""
    if row < 3:
        return [f"carrier{row}"]
    left = (
        [f"rim{row}", f"engine{engine}r{row}", f"hull{row}"]
        if row in ENGINE_ROWS
        else [f"port{row}"]
    )
    return [*left, f"{'flash' if flash else 'core'}{row}", f"carrierWing{row}"]


def cell_map(p, engine, previous=None):
    """One outlined character per part, with the original engine glyphs below."""
    cyan = "65e6f0"
    p.tile(3, 1, "STARFALL", cyan)
    p.put(23, 1, "GLYPH MAP", INK)
    p.put(40, 1, "1 box = 1 glyph", MUTED)
    p.put(62, 1, "64 columns wide", INK)
    for row in range(12):
        parts = carrier_row(row, engine)
        x = 10
        shade = cyan if row in ENGINE_ROWS else MUTED
        p.put(4, 3 + row, f"{row + 1:02}", shade)
        for part in parts:
            active = part.startswith("engine")
            if previous is not None and not active:
                x += GRID[part][1]
                continue
            p.tile(
                x,
                3 + row,
                part + "Box",
                cyan if active else "bdcfe3",
                "10303e" if active else p.bg,
            )
            x += GRID[part][1]
        p.put(76, 3 + row, f"x{len(parts)}", shade)
    p.put(4, 16, "ROWS 06-11", MUTED)
    p.put(17, 16, "4  +", INK)
    p.put(22, 16, " 10 ", p.bg, cyan)
    p.put(27, 16, "+  17  +  19  +  14  =  64 columns", INK)
    p.put(64, 16, "5 glyphs", MUTED)
    for i, state in enumerate(ENGINE_STATES):
        x = 5 + 26 * i
        fg = cyan if engine == i else MUTED
        p.put(
            x,
            18,
            "  " + state.center(10) + "  ",
            p.bg if i == engine else fg,
            cyan if i == engine else p.bg,
        )
        for j, row in enumerate(ENGINE_ROWS):
            name = f"engine{i}r{row}"
            p.tile(x + 2, 19 + j, name, cyan if i == engine else "bac9dc")
            p.put(x + 14, 19 + j, f"U+{GRID[name][0]:04X}", fg)
    p.put(4, 26, "[ E ] Cycle engine", cyan)
    p.put(29, 26, "6 glyphs x 10 columns", MUTED)
    p.put(61, 26, "[ G ] Back to game", INK)


class Starfall:
    """A short, keyboard-controlled boss fight with a stationary opening screen."""

    def __init__(self, boss_type="carrier"):
        self.boss_type = boss_type
        self.player = 42
        self.boss = 42
        self.direction = 1
        self.engine = 0
        self.hp = 8
        self.lives = 3
        self.phase = "ready"
        self.ticks = 0
        self.cooldown = 0
        self.shots = []
        self.drops = []
        self.blocked = 0
        self.flash = 0
        self.hit = 0

    @property
    def target(self):
        # The reactor center is 648 / 16 = 40.5 cells from the left edge.
        return self.boss + (8 if self.boss_type == "carrier" else 0)

    def key(self, k):
        if k == "b":
            self.blocked = self.flash = 0
            self.boss_type = "dragon" if self.boss_type == "carrier" else "carrier"
        if k == "r":
            self.__init__(self.boss_type)
        if k == " " and self.phase in ("win", "lost"):
            self.__init__(self.boss_type)
        if k == "p" and self.phase in ("run", "pause"):
            self.phase = "pause" if self.phase == "run" else "run"
        if self.phase in ("ready", "run"):
            if k in ("left", "a"):
                self.player = max(8, self.player - 2)
            if k in ("right", "d"):
                self.player = min(75, self.player + 2)
            if k == " " and self.cooldown == 0:
                self.phase = "run"
                self.shots.append((self.player, 19))
                self.cooldown = 3

    def tick(self):
        if self.phase != "run":
            return
        self.ticks += 1
        self.cooldown = max(0, self.cooldown - 1)
        self.blocked = max(0, self.blocked - 1)
        self.flash = max(0, self.flash - 1)
        self.hit = max(0, self.hit - 1)
        # A damaged engine halves the carrier speed. The dragon flies independently.
        speed = self.engine if self.boss_type == "carrier" else 0
        if speed < 2 and self.ticks % (3 if speed == 0 else 6) == 0:
            self.boss += self.direction
            if self.boss in (34, 50):
                self.direction *= -1
        keep = []
        for x, y in self.shots:
            if y == 16 and abs(x - self.target) <= (
                4 if self.boss_type == "carrier" else 5
            ):
                self.hp = max(0, self.hp - 1)
                self.flash = 2
            elif (
                y == 16
                and self.boss_type == "carrier"
                and self.engine < 2
                and 4 <= x - (self.boss - 32) < 14
            ):
                self.engine += 1
                self.blocked = 0
            elif y == 16 and self.boss_type == "carrier" and -29 <= x - self.boss <= 29:
                self.blocked = 3
            elif y > 16:
                keep.append((x, y - 1))
        self.shots = keep
        if self.ticks % 12 == 0:
            self.drops.extend(
                (x, 16) for x in (self.boss - 10, self.player, self.boss + 10)
            )
        if self.ticks % 2 == 0:
            keep = []
            for x, y in self.drops:
                if y == 19:
                    if abs(x - self.player) <= 4 and not self.hit:
                        self.lives -= 1
                        self.hit = 6
                else:
                    keep.append((x, y + 1))
            self.drops = keep
        if not self.hp:
            self.phase = "win"
        elif not self.lives:
            self.phase = "lost"


def game(p, g, previous=None):
    from random import Random

    edge = "39516e"
    cyan = "65e6f0"
    hot = "ff8877"
    p.tile(3, 1, "STARFALL", cyan)
    p.put(25, 1, "WAVE   07", VIOLET)
    p.put(40, 1, f"SCORE   {12800 + 250 * (8 - g.hp):06}", INK)
    p.put(65, 1, "HULL", VIOLET)
    for i in range(3):
        p.tile(71 + i * 3, 1, "heart", hot if i < g.lives else edge)
    p.put(3, 2, rule(78, "wire"), edge)
    rng = Random(101)
    for i in range(125):
        x, y = rng.randrange(3, 81), rng.randrange(4, 24)
        if y < 16 and g.boss - 32 <= x < g.boss + 32:
            continue
        p.put(
            x,
            y,
            rng.choice((".", ".", "·", "+", CHARS["spark"])),
            rng.choice(("6553a9", "3a427e", "484471", "725494")),
        )
    p.put(3, 3, "SUN EATER" if g.boss_type == "carrier" else "BONE WYRM", PINK)
    p.put(15, 3, CHARS["step"] * g.hp + CHARS["empty"] * (8 - g.hp), hot)
    # Keep shots outside the ship. A hit replaces the corresponding part.
    if g.boss_type == "carrier":
        engine_color = (cyan, HONEY, hot)[g.engine]
        p.put(60, 3, "ENGINE  " + ENGINE_STATES[g.engine], engine_color)
        for row in range(12):
            x = g.boss - 32
            old = carrier_row(row, *previous) if previous is not None else ()
            for name in carrier_row(row, g.engine, g.flash):
                if name in old:
                    x += GRID[name][1]
                    continue
                shade = "c7d6e5"
                if name.startswith("engine") and g.engine:
                    shade = HONEY if g.engine == 1 else "7889a3"
                elif name.startswith("flash"):
                    shade = INK
                p.tile(x, 4 + row, name, shade)
                x += GRID[name][1]
        if g.flash:
            p.put(29, 3, "CORE HIT", INK)
        elif g.blocked:
            p.put(29, 3, "ARMOR DEFLECTED", MUTED)
        else:
            p.put(29, 3, "AIM FOR THE CORE", cyan)
    else:
        p.put(55, 3, "64 COLUMNS  /  12 GLYPHS", MUTED)
        colors = (
            "bf93fe",
            "d8aeff",
            "eecbff",
            "f5deff",
            "fff1ec",
            "fff4df",
            "ffe7c7",
            "ffd4ab",
            "ffb987",
            "ff9a80",
            "fc8194",
            "e26ba8",
        )
        for i, shade in enumerate(colors):
            p.tile(g.boss - 32, 4 + i, f"dragon{i}", INK if g.flash else shade)
    for x, y in g.drops:
        p.tile(x - 1, y, "missile", hot)
    for x, y in g.shots:
        p.tile(x, y, "bolt", cyan)
    if g.phase == "ready":
        p.tile(g.target - 4, 16, "aim", cyan)
        if g.boss_type == "carrier":
            p.put(g.boss - 27, 16, " ENGINE ", MUTED)
    prefix = "falconHit" if g.hit else "falcon"
    for i in range(4):
        p.tile(g.player - 6, 20 + i, f"{prefix}{i}", hot if g.hit else INK)
    msg = {
        "ready": " SPACE TO LAUNCH ",
        "win": " SECTOR CLEAR   /   SPACE TO REPLAY ",
        "lost": " SHIP LOST   /   SPACE TO RETRY ",
        "pause": " PAUSED   /   P TO RESUME ",
    }
    if g.phase in msg:
        p.center(18, msg[g.phase], p.bg, cyan)
    p.put(
        3,
        24,
        "[A/D] Move   [Space] Fire   [G] Map   [B] Boss   [P] Pause   [R] Reset",
        MUTED,
    )
    p.footer("game", cyan)


TRACKS = (
    ("Tidal Light", "North Pier", 225),
    ("Night Crossing", "June Atlas", 208),
    ("Far From Shore", "Lake Echo", 263),
)


def stamp(t):
    return f"{t // 60}:{t % 60:02}"


def player(p, track, pos, playing, *, tracks=TRACKS, waveform=None):
    from random import Random

    gold = "ffba64"
    salmon = "ff8175"
    p.tile(3, 1, "disc", gold)
    p.tile(7, 1, "SIDEBAND", INK)
    p.put(26, 1, "/  Tape deck", MUTED)
    p.put(63, 1, "SILENT PREVIEW" if waveform is None else "ORIGINAL MIX", gold)
    colors = (
        ("b18ce2", "473567"),
        ("e299bf", "81518c"),
        ("ffcc86", "c2648b"),
        ("ffda85", "ec7974"),
        ("fff3ae", "ff9c65"),
        ("ffe498", "ffb263"),
        ("c7626f", "ffe498"),
        ("783f62", "c7626f"),
        ("362943", "783f62"),
        ("f58e69", "362943"),
        ("d96c7c", "362943"),
        ("a75984", "362943"),
    )
    for i, (fg, bg) in enumerate(colors):
        p.tile(3, 4 + i, f"cover{i}", fg, bg)
    name, artist, total = tracks[track]
    p.put(31, 4, "SIDE A   /   0" + str(track + 1), gold)
    p.put(31, 6, name, INK, bold=True)
    p.put(31, 7, artist, MUTED)
    rng = Random(track + 3)
    for j in range(24):
        a = (
            rng.randrange(3, 12)
            if j not in (0, 1, 8, 9, 16, 22, 23)
            else rng.randrange(1, 4)
        )
        fg = salmon if j < 24 * pos / total else "685474"
        p.tile(31 + 2 * j, 9, waveform[j] if waveform else f"wave{a}", fg)
    done = int(47 * pos / total)
    p.put(31, 10, rule(done), gold)
    p.tile(31 + done, 10, "spark", gold)
    p.put(32 + done, 10, rule(47 - done), "62536e")
    p.put(31, 11, stamp(pos), gold)
    p.put(75, 11, stamp(total), MUTED)
    p.tile(31, 14, "prev", MUTED)
    p.tile(38, 14, "pause" if playing else "play", gold)
    p.tile(45, 14, "next", MUTED)
    p.put(65, 14, "STEREO  /  LP", MUTED)
    p.put(3, 17, "TRACK LIST", MUTED)
    p.put(15, 17, join(trim(65)), "a16775")
    for i, (title, by, duration) in enumerate(tracks):
        bg = "3b263a" if i == track else p.bg
        fg = gold if i == track else INK
        p.put(3, 19 + i, " " * 77, fg, bg)
        p.put(4, 19 + i, f"0{i + 1}", fg, bg)
        if i == track:
            p.tile(8, 19 + i, "disc", fg, bg)
        p.put(13, 19 + i, title, fg, bg)
        p.put(46, 19 + i, by, MUTED, bg)
        p.put(75, 19 + i, stamp(duration), fg, bg)
    p.put(
        3,
        23,
        "[ Up / Down ] Track     [ Left / Right ] Seek     [ Space ] Play / Pause",
        MUTED,
    )
    p.footer("player", gold)


class Gallery:
    def __init__(self, page):
        self.page = PAGES.index(page) if page in PAGES else 0
        self.go = False
        self.prompt_widths = PROMPT_WIDTHS
        self.length = 65
        self.style = 0
        self.focus = 3
        self.span = 78
        self.game = Starfall()
        self.grid = False
        self.preview_engine = 0
        self.last_carrier = None
        self.track = 0
        self.pos = 89
        self.playing = False

    @property
    def name(self):
        return PAGES[self.page]

    def key(self, k):
        if k == "\t":
            self.page = (self.page + 1) % len(PAGES)
        elif len(k) == 1 and "1" <= k <= str(len(PAGES)):
            self.page = int(k) - 1
        elif self.name == "powerlevel10k":
            if k == "t":
                self.go = not self.go
        elif self.name == "borders":
            if k == "t":
                self.style = (self.style + 1) % len(STYLES)
            if k in ("+", "=", "right"):
                self.length = min(78, self.length + 1)
            if k in ("-", "left"):
                self.length = max(4, self.length - 1)
        elif self.name == "agents" and k in ("-", "+", "=", "left", "right"):
            self.span = min(78, max(64, self.span + (-1 if k in ("-", "left") else 1)))
        elif self.name == "agents" and k in ("up", "down", "j", "k"):
            self.focus = (self.focus + (1 if k in ("down", "j") else -1)) % 4
        elif self.name == "game":
            if k == "g":
                self.grid = not self.grid
                self.preview_engine = self.game.engine
            elif self.grid and k == "e":
                self.preview_engine = (self.preview_engine + 1) % len(ENGINE_STATES)
            elif not self.grid:
                self.game.key(k)
        elif self.name == "player":
            if k == " ":
                self.playing = not self.playing
            if k in ("up", "down", "j", "k"):
                self.track = (self.track + (1 if k in ("down", "j") else -1)) % len(
                    TRACKS
                )
                self.pos = 0
            if k in ("left", "right"):
                self.pos = min(
                    TRACKS[self.track][2],
                    max(0, self.pos + (10 if k == "right" else -10)),
                )

    def period(self):
        if self.name == "game" and not self.grid and self.game.phase == "run":
            return 0.105
        if self.name == "player" and self.playing:
            return 1
        return None

    def tick(self):
        if self.name == "game" and not self.grid:
            self.game.tick()
        if self.name == "player" and self.playing:
            self.pos += 1
            if self.pos >= TRACKS[self.track][2]:
                self.key("down")

    def draw(self, cols, rows, *, incremental=False):
        last, self.last_carrier = self.last_carrier, None
        if cols < W or rows < H:
            return f"\033[0m\033[2J\033[HEnlarge to {W} x {H} or press Q to quit."
        loom_bg = ("160e1e", "071521", "10121f", "10121f")[self.style]
        backgrounds = {
            "powerlevel10k": "000000",
            "borders": loom_bg,
            "agents": "0a101a",
            "game": "0b1220",
            "player": "171322",
        }
        p = Page(cols, rows, backgrounds[self.name])
        if self.name == "powerlevel10k":
            powerlevel10k(p, self.go, self.prompt_widths)
        elif self.name == "borders":
            loom(p, self.length, STYLES[self.style])
        elif self.name == "agents":
            agents(p, self.focus, self.span)
        elif self.name == "game":
            previous = None
            if incremental and (self.grid or self.game.boss_type == "carrier"):
                # Motion and resize invalidate all piece positions. At a fixed
                # position the HUD and playfield can change independently.
                key = (cols, rows, self.grid, self.game.boss)
                if last and key == last[0]:
                    previous = last[1]
                    p.out[0] = f"\033[0;48;2;{color(p.bg)}m"
                    if not self.grid:
                        p.out[0] += (
                            f"\033[{p.dy + 4};{cols}H\033[1J\033[{p.dy + 17};1H\033[J"
                        )
                self.last_carrier = (key, (self.game.engine, bool(self.game.flash)))
            if self.grid:
                cell_map(p, self.preview_engine, previous)
            else:
                game(p, self.game, previous)
        else:
            player(p, self.track, self.pos, self.playing)
        return p.result()


def keys(data):
    for i, key in enumerate(("up", "down", "right", "left")):
        data = data.replace(b"\x1b[" + bytes([65 + i]), bytes([16 + i]))
    for b in data:
        if 16 <= b <= 19:
            yield ("up", "down", "right", "left")[b - 16]
        else:
            yield chr(b).lower()


def main(view):
    # The web exporter also imports the scene definitions on Windows.
    import select
    import termios
    import tty
    from time import monotonic

    from glyph_width import Terminal

    terminal = Terminal()
    pending = b""
    app = Gallery(view)
    old = termios.tcgetattr(0)
    out = sys.stdout
    size = None
    dirty = True
    deadline = None
    try:
        tty.setraw(0)
        out.write("\033[?1049h\033[?25l")
        while True:
            new = os.get_terminal_size()
            if dirty or size != new:
                if app.name == "powerlevel10k" and size != new:
                    out.flush()
                    spans = terminal.glyph_widths(PROMPT_WIDTHS)
                    pending += terminal.take_input()
                    if terminal.status == "query":
                        app.prompt_widths = dict(zip(PROMPT_WIDTHS, spans))
                    else:
                        app.prompt_widths = PROMPT_WIDTHS
                size = new
                out.write(
                    "\033[?2026h" + app.draw(*size, incremental=True) + "\033[?2026l"
                )
                out.flush()
                dirty = False
            interval = app.period() if size.columns >= W and size.lines >= H else None
            if interval is None:
                deadline = None
            elif deadline is None:
                deadline = monotonic() + interval
            timeout = (
                0.25
                if deadline is None
                else min(0.25, max(0.0, deadline - monotonic()))
            )
            if pending or select.select([0], [], [], timeout)[0]:
                data, pending = pending or os.read(0, 128), b""
                if not data:
                    break
                for k in keys(data):
                    if k in ("q", "\x03", "\x04"):
                        return
                    previous = app.page
                    app.key(k)
                    if previous != app.page:
                        deadline = None
                        size = None
                    dirty = True
            if deadline is not None and monotonic() >= deadline:
                app.tick()
                dirty = True
                deadline = None
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, old)
        out.write("\033[0m\033[?25h\033[?1049l")
        out.flush()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else PAGES[0])
