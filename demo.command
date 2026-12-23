#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "${1:-}" = --ratatui ]; then
    shift
    if [ -n "${KITTY_BIN:-}" ]; then
        kitty_bin=$KITTY_BIN
    elif command -v kitty >/dev/null; then
        kitty_bin=kitty
    elif [ -x /Applications/kitty.app/Contents/MacOS/kitty ]; then
        kitty_bin=/Applications/kitty.app/Contents/MacOS/kitty
    elif [ -x build/kitty-stock/kitty/launcher/kitty ]; then
        kitty_bin=build/kitty-stock/kitty/launcher/kitty
    elif [ -x kitty/kitty/launcher/kitty ]; then
        kitty_bin=kitty/kitty/launcher/kitty
    else
        echo "Install Kitty or set KITTY_BIN. See CONTRIBUTING.md." >&2
        exit 1
    fi
    cargo build --locked --manifest-path ratatui/Cargo.toml --example icons --target-dir build/ratatui
    exec "$kitty_bin" +launch demo/ratatui.py "$PWD/build/ratatui/debug/examples/icons" "$@"
fi
if [ ! -f kitty/dev.sh ]; then
    echo "Set up the patched Kitty checkout first. See 'Inspect or reproduce the fork' in CONTRIBUTING.md." >&2
    exit 1
fi
if [ ! -x kitty/kitty/launcher/kitty ]; then
    (cd kitty && ./dev.sh build)
fi
exec kitty/kitty/launcher/kitty +launch demo/launch.py "$@"
