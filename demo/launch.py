"""Run with kitty +launch. The demo fonts are private to this kitty process."""

import sys
from pathlib import Path

from kitty.fast_data_types import add_font_file
from kitty.main import main

root = Path(__file__).resolve().parents[1]
pages = (
    "--query",
    "--gallery",
    "--powerlevel10k",
    "--borders",
    "--agents",
    "--game",
    "--player",
)
page = next((flag for flag in pages if flag in sys.argv), None)
if page:
    sys.argv.remove(page)
    add_font_file(str(root / "font/OrnamentGrid-Regular.ttf"))
    add_font_file(str(root / "font/StarfallMono-Regular.ttf"))
    add_font_file(str(root / "font/PromptSymbols-Regular.ttf"))

for path in (
    root / "Resources/SimpleIcons-Fit.otf",
    root / "font/SimpleIconsCaps-Regular.ttf",
    root / "font/SimpleIconsGrid-Regular.ttf",
    root / "font/OrnamentMono-Regular.ttf",
):
    if not path.is_file():
        raise FileNotFoundError(path)
    # Core Text can return False when the font is already registered.
    add_font_file(str(path))

use_fit = page == "--query" or "--original" in sys.argv
if "--original" in sys.argv:
    sys.argv.remove("--original")
if use_fit:
    sys.argv.extend(["-o", "symbol_map U+EA76,U+EA7A Simple Icons Fit"])

view = []
if "--catalog" in sys.argv:
    sys.argv.remove("--catalog")
    view.append("--catalog")
if "--prompt" in sys.argv:
    sys.argv.remove("--prompt")
    view.append("--prompt")
    for option in (
        "initial_window_width 60c",
        "initial_window_height 13c",
        "macos_quit_when_last_window_closed yes",
        "color12 #87c4ff",
        "color13 #c1aeff",
        "color14 #64e8e1",
    ):
        sys.argv.extend(["-o", option])

config = "gallery.conf" if page else "kitty.conf"
script = "gallery.py" if page else "specimen.py"
if page == "--query":
    script = "query.py"
    sys.argv.extend(["-o", "initial_window_width 86c"])
elif page:
    view = [page[2:]]

platform_options = []
if sys.platform.startswith("linux"):
    platform_options = ["-o", "font_family DejaVu Sans Mono"]
    if page:
        # Start with the face's native metrics instead of Menlo's correction.
        platform_options.extend(["-o", "modify_font cell_height 100%"])

# The native launcher parsed +launch, not the new argv below.
sys.kitty_run_data.pop("cli_flags", None)
sys.argv = [
    "kitty",
    "--config",
    str(root / "demo" / config),
    "--title",
    "Font-Aware Cell Widths for Terminals",
    *platform_options,
    *sys.argv[1:],
    "python3",
    str(root / "demo" / script),
    *view,
]
main()
