"""Capture native gallery text runs without terminal escapes or keyboard prompts."""

import json
from pathlib import Path

import gallery as native


class Scene(native.Page):
    def __init__(self, bg, height, cell_height=44):
        super().__init__(native.W, native.H, bg)
        self.cell_height = cell_height
        self.rows = [[] for _ in range(height)]

    def put(self, x, y, text, fg=native.INK, bg=None, bold=False):
        if y < len(self.rows) and text:
            self.rows[y].append([x, text, fg, bg or self.bg, bold])

    def export(self):
        return {"bg": self.bg, "rows": self.rows, "height": self.cell_height}


def prompts(go):
    """Keep the icon rows as left and right runs so the browser can reflow them."""
    rows = []

    def line(y, left, right=(), fill=" ", margin=5):
        if y in (5, 13, 21):
            rows.append({"left": left, "right": right, "fill": fill, "margin": margin})
        elif y in (6, 14, 22):
            rows[-1]["cursor"] = [left, right]

    native.powerlevel10k_lines(go, line)
    return rows


def specimens():
    p = Scene("10151b", 14, 49)
    colors = (native.MINT, native.BLUE, native.HONEY)
    for i, mode in enumerate(("BASELINE", "CENTER", "FILL")):
        x = 3 + 27 * i
        p.put(x, 1, mode, colors[i])
        amd, amg = ((0xEA76, 0xEA7A), (0xE120, 0xE121), (0xE122, 0xE123))[i]
        p.put(x, 3, chr(amd), colors[i])
        p.put(x, 5, chr(amg), colors[i])
        for band in range(3):
            p.put(x, 8 + band, chr(0xE110 + 3 * i + band), colors[i])
        p.put(x, 12, f"U+{0xE110 + 3 * i:04X} – U+{0xE112 + 3 * i:04X}", native.MUTED)
    catalog = Scene("10151b", 21, 49)
    for i, name in enumerate(DIVIDERS):
        y = 2 * i + 2
        catalog.put(3, y, f"U+{0xE100 + i:04X}", native.MUTED)
        catalog.put(13, y, name)
        catalog.put(26, y, chr(0xE100 + i), (*colors, native.VIOLET)[i % 4])
    return p.export(), catalog.export()


DIVIDERS = [
    "Facet",
    "Polaris",
    "Lattice",
    "Orbit",
    "Laurel",
    "Pulse",
    "Marquee",
    "Braid",
    "Horizon",
]


def scenes():
    agents = Scene("0a101a", 23)
    native.agents(agents, 3, 78)
    alignment, dividers = specimens()
    result = {
        "agents": agents.export(),
        "alignment": alignment,
        "dividers": dividers,
    }
    scores = json.loads((Path(__file__).parent / "site/music/tracks.json").read_text())
    tracks = [(s["title"], "Sideband", s["seconds"]) for s in scores]
    for i, score in enumerate(scores):
        player = Scene("171322", 23)
        levels = score["spectrum"][0]
        preview = [f"wavePair{levels[j : j + 2]}" for j in range(24)]
        native.player(player, i, 0, False, tracks=tracks, waveform=preview)
        result["player" if i == 0 else f"player{i}"] = player.export()
    for style, bg in zip(native.STYLES, ("160e1e", "071521", "10121f", "10121f")):
        p = Scene(bg, 17)
        native.loom(p, 65, style)
        result[style] = p.export()
    for boss in ("carrier", "dragon"):
        p = Scene("0b1220", 25)
        game = native.Starfall(boss)
        game.phase = "run"
        game.shots = [(42, 17)]
        game.drops = [(26, 18), (56, 19)]
        native.game(p, game)
        p.rows[24].clear()
        result[boss] = p.export()
    return result
