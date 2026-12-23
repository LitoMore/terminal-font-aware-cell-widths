"""Run the native Ratatui example with a process-private Code 7 font."""

import sys
from pathlib import Path

from kitty.fast_data_types import add_font_file
from kitty.main import main

root = Path(__file__).resolve().parents[1]
add_font_file(str(root / "ratatui/code7.ttf"))
sys.kitty_run_data.pop("cli_flags", None)
sys.argv = [
    "kitty",
    "--config",
    "NONE",
    "--title",
    "Ratatui icon widths",
    "-o",
    "symbol_map U+EA76,U+EA7A,U+EA81,U+EADB,U+EAFD,U+EB77,U+EE68,U+EE86 Simple Icons Code 7",
    "-o",
    "font_size 20",
    "-o",
    "background #0d1621",
    "-o",
    "foreground #e5eef7",
    "-o",
    "color8 #91a8c0",
    "-o",
    "color14 #65efdb",
    "-o",
    "color11 #ffd483",
    *(["-o", "font_family Menlo"] if sys.platform == "darwin" else []),
    "-o",
    "remember_window_size no",
    "-o",
    "initial_window_width 44c",
    "-o",
    "initial_window_height 11c",
    "-o",
    "window_padding_width 12",
    "-o",
    "macos_quit_when_last_window_closed yes",
    *sys.argv[2:],
    sys.argv[1],
    "--osc66",
]
main()
