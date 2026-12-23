"""Compare local wcwidth with a single live XTGETTCAP measurement batch."""

import os
import select
import termios
import tty

from gallery import CHARS
from glyph_width import Terminal, wcwidth
from specimen import column, emit, paint

SAMPLES = (
    ("ASCII", "A"),
    ("CJK", "中"),
    ("AMD", "\uea76"),
    ("AMG", "\uea7a"),
    ("Laurel", "\ue104"),
    ("Candy", CHARS["candyscroll11"]),
    ("Rule", CHARS["rule16"]),
    ("Go", "\uee86"),
)
GLYPHS = [c for _, c in SAMPLES] + [CHARS["carrier0"]]
MINT, CORAL, MUTED, WHITE = "65efdb", "ff917c", "95abc1", "e5eef7"
LOCAL = [max(1, wcwidth(c)) for c in GLYPHS]


def at(y, x=3):
    return f"\033[{y};{x}H"


def verify(widths):
    """The optional visible verification step, separate from the read-only query."""
    values = []
    for char in GLYPHS + ["\033]66;w=3;\uea76\a"]:
        emit(at(22) + "\033[2K")
        before = column()
        emit(char)
        values.append(column() - before)
    emit(at(22) + "\033[2K")
    if values != widths + [3]:
        return f"Mismatch: CPR {values}, expected {widths + [3]}"
    return "CPR verified: " + "  ".join(map(str, values[:-1])) + "   OSC 66: 3"


def table(widths, status):
    right = MINT if status == "query" else CORAL
    out = ["\033[2J", at(2), paint(WHITE, "Glyph Width Query"), at(2, 50)]
    out.append(
        paint(
            right,
            "XTGETTCAP   "
            + (
                f"1 batch / {len(GLYPHS)} glyphs"
                if status == "query"
                else "fallback / " + status
            ),
        )
    )
    out += [
        at(4),
        "GLYPH",
        at(4, 12),
        paint(CORAL, "wcwidth()"),
        at(4, 57),
        paint(right, "Query" if status == "query" else "Local fallback"),
    ]
    for i, (name, char) in enumerate(SAMPLES):
        out += [at(i + 6), paint(MUTED, name)]
        for x, n, color in ((12, LOCAL[i], CORAL), (57, widths[i], right)):
            if x == 57 and status != "query":
                out += [at(i + 6, x), paint(MUTED, f"Local estimate {n:2}")]
                continue
            # Padding comes only from the application's estimate.
            out += [
                at(i + 6, x),
                paint(WHITE, char),
                " " * max(0, 19 - n),
                paint(color, f"│ {n:2}"),
            ]
    out += [
        at(15),
        paint(
            MUTED,
            "Each bar should line up. Numbers show the application's width estimate."
            if status == "query"
            else "No measurement available. Both edits use local widths. Space retries.",
        ),
    ]
    out += [
        at(24),
        paint(
            MUTED,
            "1-8 Select   B Back   D Delete   R Redraw   V Verify   Space Refresh   Q Quit",
        ),
    ]
    return "".join(out)


def editor(i, widths, action, status):
    name, char = SAMPLES[i]
    descriptions = {
        "b": "Move back to the first cell of the glyph",
        "d": "Delete the glyph and close the gap before END",
        "r": "Rewrite END without touching the glyph",
    }
    out = [at(y) + "\033[2K" for y in range(16, 22)]
    out += [at(16), paint(WHITE, f"{i + 1}  {name}    {descriptions[action]}")]
    for y, label, n, color in (
        (18, "Local", LOCAL[i], CORAL),
        (
            20,
            "Query" if status == "query" else "Fallback",
            widths[i],
            MINT if status == "query" else CORAL,
        ),
    ):
        out += [at(y), paint(color, label), at(y, 15), "A", char, "END"]
        if action == "b":
            out += [
                f"\033[{3 + n}D\033[B",
                paint(color, "^"),
                at(y, 54),
                f"CUB {3 + n}",
            ]
        elif action == "d":
            out += [at(y, 16), f"\033[{n}P", at(y, 54), f"DCH {n}"]
        else:
            out += [at(y, 16 + n), paint(color, "NEW"), at(y, 54), f"CHA {16 + n}"]
    return "".join(out)


def main():
    terminal = Terminal(timeout=0.8)
    original = termios.tcgetattr(0)
    size = None
    selected, action = 2, "b"
    queued = b""
    in_dcs = escaped = False
    try:
        tty.setraw(0, termios.TCSANOW)
        emit("\033[?1049h\033[?25l\033[0m")
        while True:
            current = os.get_terminal_size()
            if size != current:
                size = current
                if size.columns < 84 or size.lines < 25:
                    emit("\033[2J\033[HResize to 84 x 25 or press Q to quit.")
                else:
                    widths = terminal.glyph_widths(GLYPHS)
                    queued += terminal.take_input()
                    emit(
                        table(widths, terminal.status)
                        + editor(selected, widths, action, terminal.status)
                    )
            if not queued:
                if not select.select([0], [], [], 0.25)[0]:
                    continue
                queued = os.read(0, 256)
                if not queued:
                    return
            k, queued = chr(queued[0]), queued[1:]
            if k in ("\x03", "\x04"):
                return
            # A delayed DCS reply can arrive in fragments between key presses.
            if escaped:
                escaped = False
                if k == "P":
                    in_dcs = True
                elif k == "\\":
                    in_dcs = False
                continue
            if k == "\x1b":
                escaped = True
                continue
            if in_dcs:
                continue
            k = k.lower()
            if k == "q":
                return
            if k == " ":
                size = None
                continue
            if size.columns < 84 or size.lines < 25:
                continue
            if k == "v":
                report = verify(widths)
                emit(
                    at(22) + paint(MINT if report.startswith("CPR") else CORAL, report)
                )
                continue
            if k in "12345678":
                selected = int(k) - 1
            elif k in "bdr":
                action = k
            else:
                continue
            emit(editor(selected, widths, action, terminal.status))
    finally:
        emit("\033[0m\033[?25h\033[?1049l")
        termios.tcsetattr(0, termios.TCSANOW, original)


if __name__ == "__main__":
    main()
