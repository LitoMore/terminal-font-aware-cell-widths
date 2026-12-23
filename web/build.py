"""Prepare the fonts, WebAssembly and layout data consumed by Vite."""

import json
import subprocess
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
BUILD = ROOT / "build"
OUT = WEB / "site" / "generated"
FONT = BUILD / "web-fonts"
sys.path.insert(0, str(ROOT / "demo"))
import gallery as native
from scenes import DIVIDERS, prompts, scenes


def shrink(source, name, points):
    font = TTFont(ROOT / source, recalcTimestamp=False)
    options = subset.Options()
    # The prompt subset carries a complete OFL in its name table. Include
    # that notice once in the playground notices instead of in the Wasm too.
    options.name_IDs = [0, 1, 2, 4, 6, 14] if name == "prompt.ttf" else ["*"]
    sub = subset.Subsetter(options)
    sub.populate(unicodes=points)
    sub.subset(font)
    if set(font.getBestCmap()) != set(points):
        raise ValueError(f"Unexpected character set in {name}")
    font.save(FONT / name)


def manifest():
    gallery = scenes()
    used = {
        ord(ch)
        for screen in gallery.values()
        for line in screen["rows"]
        for _, text, *_ in line
        for ch in text
    }
    borders = {
        style: [native.scroll(n, style) for n in range(4, 79)]
        for style in native.STYLES
    }
    names = {
        name for lengths in borders.values() for pieces in lengths for name in pieces
    }
    names.update(
        f"{stem}{row}" for stem in ("rose", "candy", "circuit") for row in range(5)
    )
    names.update(f"dragon{row}" for row in range(12))
    names.update(f"rule{size}" for size in (1, 2, 4, 8, 16, 32))
    names.update(f"wavePair{i:02}" for i in range(100))
    names.add("pause")
    names.update(
        (
            "STARFALL",
            "LOOM",
            "heart",
            "aim",
            "bolt",
            "missile",
            "spark",
            "step",
            "empty",
            "crystal",
        )
    )
    names.update(
        k
        for k, (cp, _) in native.GRID.items()
        if cp in used or (cp >= 0xE400 and not k.endswith("Box"))
    )
    # No column counts are exported. The browser must measure each outline.
    points = {name: native.GRID[name][0] for name in sorted(names)}
    shrink(
        "font/OrnamentGrid-Regular.ttf",
        "grid.ttf",
        [v for v in points.values() if v < 0xE400],
    )
    symbols = {
        "Folder": ord(native.FOLDER),
        "GitHub": ord(native.GITHUB),
        "Branch": ord(native.BRANCH),
        "Hourglass": ord(native.TIMER),
        "Clock": ord(native.CLOCK),
    }
    shrink("font/PromptSymbols-Regular.ttf", "prompt.ttf", list(symbols.values()))
    points.update(symbols)
    fit = {
        "Ubuntu": ord(native.UBUNTU),
        "Go": ord(native.GO),
        "AMD": 0xEA76,
        "AMG": 0xEA7A,
    }
    # Keep the same private-use scalars in both faces for the Ratatui comparison.
    with TTFont(ROOT / "ratatui/code7.ttf") as code:
        fit_points = set(fit.values()).union(code.getBestCmap())
    shrink("Resources/SimpleIcons-Fit.otf", "fit.otf", sorted(fit_points))
    points.update(fit)
    points.update({name: 0xE100 + i for i, name in enumerate(DIVIDERS)})
    points.update({f"frame{i}": 0xE110 + i for i in range(9)})
    points.update(centerAMD=0xE120, centerAMG=0xE121, fillAMD=0xE122, fillAMG=0xE123)
    rows = [
        [
            [native.carrier_row(i, engine, flash) for i in range(12)]
            for engine in range(3)
        ]
        for flash in (False, True)
    ]
    return {
        "points": points,
        "rows": rows,
        "borders": borders,
        "scenes": gallery,
        "prompts": {"src": prompts(False), "api": prompts(True)},
    }


def rust_notices():
    """Read notices from the exact crates that Cargo fetched for this build."""
    metadata = subprocess.check_output(
        [
            "cargo",
            "metadata",
            "--locked",
            "--offline",
            "--format-version=1",
            "--filter-platform",
            "wasm32-unknown-unknown",
        ],
        cwd=WEB,
    )
    for package in json.loads(metadata)["packages"]:
        if not package["source"] or package["name"] == "ttf-parser":
            continue
        directory = Path(package["manifest_path"]).parent
        title = f"{package['name']} {package['version']}"
        # Prefer MIT for dual-licensed crates. ryu also offers Boost.
        for name in ("LICENSE-MIT", "LICENSE-BOOST", "LICENSE"):
            path = directory / name
            if path.is_file():
                yield title, path
                break
        else:
            raise ValueError(f"Missing notice for {title}")
        if (directory / "LICENSE-UNICODE").is_file():
            yield title + " (Unicode)", directory / "LICENSE-UNICODE"


def main():
    FONT.mkdir(parents=True, exist_ok=True)
    data = manifest()
    subprocess.run(
        [
            "cargo",
            "build",
            "--release",
            "--locked",
            "--target",
            "wasm32-unknown-unknown",
        ],
        cwd=WEB,
        check=True,
    )
    wasm = (
        WEB
        / "target/wasm32-unknown-unknown/release/terminal_font_aware_cell_widths.wasm"
    ).read_bytes()
    OUT.mkdir(exist_ok=True)
    (OUT / "terminal-font-aware-cell-widths.wasm").write_bytes(wasm)
    (OUT / "demo.json").write_text(json.dumps(data, separators=(",", ":")))
    notices = [
        ("WebAssembly Playground", ROOT / "LICENSE"),
        ("ttf-parser (MIT)", WEB / "ttf-parser-LICENSE.txt"),
        *rust_notices(),
        (
            (
                "Prompt Symbols (modified subset of Font Awesome 4.7.0)\n"
                "Copyright Dave Gandy 2016. All rights reserved.\n"
                "SIL Open Font License 1.1 as reproduced below.\n\n"
                "Ornament Mono, Ornament Grid and Starfall Mono"
            ),
            ROOT / "font/OFL.txt",
        ),
        ("Sideband (CC0 1.0)", WEB / "site/music/NOTICE.txt"),
        (
            "Simple Icons Fit, Code 7, Caps and Grid",
            ROOT / "Resources/SimpleIcons-LICENSE.md",
        ),
        ("Simple Icons disclaimer", ROOT / "Resources/DISCLAIMER.md"),
    ]
    (OUT / "notices.txt").write_text(
        "\n\n".join(
            f"{title}\n\n{path.read_text(encoding='utf-8').strip()}"
            for title, path in notices
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"{len(wasm):,} bytes of WebAssembly in {OUT}")


if __name__ == "__main__":
    main()
