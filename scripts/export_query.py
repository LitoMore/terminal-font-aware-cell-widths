"""Export only the changes on top of the reviewed base patch, without staging."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
BASE = ROOT / "patches/terminal-font-aware-cell-widths.patch"


def export():
    BUILD.mkdir(exist_ok=True)
    # A separate index gives git diff a base tree without a commit or checkout.
    with tempfile.TemporaryDirectory() as tmp:

        def git(*args):
            return subprocess.check_output(
                ["git", *args],
                cwd=ROOT / "kitty",
                env={**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")},
            )

        git("read-tree", "HEAD")
        git("apply", "--cached", str(BASE))
        changes = git("diff", "--binary")
        if not changes:
            raise SystemExit("No changes beyond the base Kitty patch")
        (BUILD / "04-glyph-width-query.patch").write_bytes(changes)
        shutil.copyfile(ROOT / "kitty/LICENSE", BUILD / "kitty-LICENSE")


if __name__ == "__main__":
    export()
