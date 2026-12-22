#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -f kitty/dev.sh ]; then
    echo "Set up the patched Kitty checkout first. See 'Inspect or reproduce the fork' in CONTRIBUTING.md." >&2
    exit 1
fi
if [ ! -x kitty/kitty/launcher/kitty ]; then
    (cd kitty && ./dev.sh build)
fi
exec kitty/kitty/launcher/kitty +launch demo/launch.py "$@"
