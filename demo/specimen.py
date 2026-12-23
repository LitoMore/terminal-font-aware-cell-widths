"""Print actual text and count columns using the terminal's cursor reports."""

import os
import re
import select
import sys
import termios
import time
import tty

mint, blue, peach, violet, white, muted = (
    "85e3bd",
    "87c4ff",
    "ffc68a",
    "c1aeff",
    "e0e9ed",
    "94a7b7",
)


def paint(color, text):
    r, g, b = bytes.fromhex(color)
    return f"\033[38;2;{r};{g};{b}m{text}\033[0m"


def emit(text):
    sys.stdout.write(text)
    sys.stdout.flush()


def column():
    emit("\033[6n")
    data = b""
    deadline = time.monotonic() + 1
    while (
        len(data) < 64
        and select.select([0], [], [], max(0, deadline - time.monotonic()))[0]
    ):
        data += os.read(0, 1)
        if match := re.search(rb"\033\[\d+;(\d+)R", data):
            return int(match[1])
    raise RuntimeError("No cursor position report received")


def row(cp, color, name, explicit=0):
    ch = chr(cp)
    text = f"\033]66;w={explicit};{ch}\a" if explicit else ch
    emit(
        "  "
        + paint(muted, f"U+{cp:04X}   ")
        + paint(white, f"{name:<11}")
        + paint(muted, "│")
    )
    before = column()
    emit(paint(color, text))
    span = column() - before
    emit(paint(muted, "│") + "\033[76G" + paint(color, f"{span:>2}") + "\r\n")


def heading():
    emit("\033[2J\033[H\033[?25l")
    emit(
        "  "
        + paint(mint, "Font-Aware Cell Widths for Terminals")
        + "\033[60G"
        + paint(muted, "Live cursor reports")
        + "\r\n\r\n"
    )


def prompts():
    """Print sample prompts without handing the wide glyph to a line editor."""
    emit("\033[2J\033[H\033[?25l")
    go = "\uee86"
    for title, prefix, suffix in (
        (
            "Starship style",
            paint(blue, "~/api") + " on " + paint(violet, "main") + " via \033[96m",
            " v1.26.0\033[0m " + paint(mint, "❯"),
        ),
        (
            "Powerlevel10k style",
            (
                "\033[30;104m ~/api \033[94;105m\ue0b0\033[30m main "
                "\033[95;106m\ue0b0\033[30m "
            ),
            " 1.26.0 \033[0;96m\ue0b0\033[0m",
        ),
    ):
        emit(
            "  "
            + paint(white, title)
            + "\033[49G"
            + paint(muted, "GO WIDTH")
            + "\r\n\r\n"
        )
        for fixed in (True, False):
            emit("  " + prefix)
            before = column()
            emit(f"\033]66;w=2;{go}\a" if fixed else go)
            width = column() - before
            caption = ("Fixed" if fixed else "Auto ") + f"  {width:2d}"
            emit(
                suffix
                + " go test"
                + "\033[49G"
                + paint(peach if fixed else mint, caption)
            )
            emit("\r\n\r\n")
    emit("  " + paint(muted, "Simple Icons Fit   ·   U+EE86   ·   Q to close"))
    while os.read(0, 1) not in (b"q", b"Q", b"\x03", b"\x1b", b""):
        pass


def catalog():
    heading()
    emit(
        "  "
        + paint(muted, "CODE     GLYPH       OUTPUT")
        + "\033[73G"
        + paint(muted, "CELLS")
        + "\r\n"
    )
    row(0xEA76, mint, "AMD")
    row(0xEA76, peach, "OSC 66 w=3", 3)
    row(0xEA7A, blue, "AMG")
    emit(
        "\r\n  "
        + paint(mint, "Ornament Mono")
        + paint(muted, "   /   One character per divider")
        + "\r\n\r\n"
    )
    for i, name in enumerate(
        (
            "Facet",
            "Polaris",
            "Lattice",
            "Orbit",
            "Laurel",
            "Pulse",
            "Marquee",
            "Braid",
            "Horizon",
        )
    ):
        row(0xE100 + i, (mint, blue, violet, peach)[i % 4], name)
    emit(
        "\r\n  "
        + paint(muted, "Select part of a divider and copy it. Then try")
        + "  "
        + paint(mint, r"printf 'A\uEA76B\n'")
        + "\r\n\r\n"
    )


def compare(codes, counts=True):
    captions = []
    for start, color, code in zip((3, 30, 57), (mint, blue, peach), codes):
        emit(f"\033[{start}G")
        if counts:
            before = column()
        emit(paint(color, chr(code)))
        if counts:
            span = column() - before
            captions.append(
                f"\033[{start}G" + paint(muted, f"U+{code:04X}  ·  {span} cells")
            )
    if captions:
        emit("\r\n" + "".join(captions))
    emit("\r\n")


def show():
    heading()
    for start, color, name in (
        (3, mint, "BASELINE"),
        (30, blue, "CENTER"),
        (57, peach, "FILL"),
    ):
        emit(f"\033[{start}G" + paint(color, name + "  " + "─" * (24 - len(name) - 2)))
    emit("\r\n")
    compare((0xEA76, 0xE120, 0xE122))
    emit("\r\n")
    compare((0xEA7A, 0xE121, 0xE123))
    emit("\r\n")
    for i in range(3):
        compare((0xE110 + i, 0xE113 + i, 0xE116 + i), False)
    emit(
        "\r\n  "
        + paint(muted, "Three rows, one glyph per row. Try")
        + "  "
        + paint(peach, r"printf '\uE116\n\uE117\n\uE118\n'")
        + "\r\n\r\n"
    )
    emit(
        "  "
        + paint(mint, "Ornament Mono")
        + paint(muted, "   /   Centered dividers")
        + "\033[73G"
        + paint(muted, "CELLS")
        + "\r\n"
    )
    for i, name in (
        (1, "Polaris"),
        (4, "Laurel"),
        (5, "Pulse"),
        (7, "Braid"),
        (8, "Horizon"),
    ):
        row(0xE100 + i, (mint, blue, violet, peach)[i % 4], name)
    emit("\r\n")
    row(0xEA76, peach, "OSC 66 w=3", 3)
    emit("\r\n")


if __name__ == "__main__":
    attrs = termios.tcgetattr(0)
    try:
        tty.setraw(0)
        if "--prompt" in sys.argv:
            prompts()
            sys.exit(0)
        elif "--catalog" in sys.argv:
            catalog()
        else:
            show()
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, attrs)
        emit("\033[?25h")
    if sys.platform == "darwin":
        os.environ["PS1"] = "%F{cyan}kitty%f %F{green}>%f "
        os.execl("/bin/zsh", "zsh", "-f", "-i")
    os.environ["PS1"] = "kitty > "
    os.execlp("bash", "bash", "--noprofile", "--norc", "-i")
