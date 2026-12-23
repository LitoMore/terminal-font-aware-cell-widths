"""Exercise actual terminal I/O in a private, short-lived Kitty window."""

import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(fallback=False):
    with tempfile.TemporaryDirectory(prefix="glyph-query-", dir="/tmp") as tmp:
        address = "unix:" + str(Path(tmp) / "control.sock")

        def remote(*args):
            return subprocess.check_output(
                [ROOT / "kitty/kitty/launcher/kitten", "@", "--to", address, *args],
                text=True,
                timeout=5,
            )

        def wait_for(marker):
            end = time.monotonic() + 12
            screen = ""
            while time.monotonic() < end and proc.poll() is None:
                if Path(tmp, "control.sock").exists():
                    screen = remote("get-text")
                    if marker in screen:
                        return screen
                time.sleep(0.1)
            raise AssertionError(f"Missing {marker!r} in {screen!r}")

        proc = subprocess.Popen(
            [
                ROOT / "demo.command",
                "--query",
                "--start-as=minimized",
                *(["-o", "env TMUX=simulated"] if fallback else []),
                f"--listen-on={address}",
                "-o",
                "allow_remote_control=socket-only",
            ],
            cwd=ROOT,
        )
        try:
            if fallback:
                screen = wait_for("fallback / multiplexer")
                assert (
                    "Local estimate" in screen and "No measurement available" in screen
                )
                remote("send-text", "q")
                proc.wait(timeout=5)
                return
            wait_for("1 batch / 9 glyphs")
            remote("send-text", "rv")
            screen = wait_for("CPR verified")
            print(screen.rstrip())
            if "--capture" in sys.argv:
                remote("screenshot", str(ROOT / "docs/query.png"))
            for keys, marker in (("4d", "DCH 1"), ("r", "CHA 17"), ("b", "CUB 4")):
                remote("send-text", keys)
                result = wait_for(marker)
                assert "4  AMG" in result and "OSC 66: 3" in result
                if keys == "r":
                    assert "A\uea7aNEW" in result
                elif keys == "4d":
                    assert "AEND" in result
            remote("send-text", "8r")
            assert "8  Go" in wait_for("A\uee86NEW")
            remote("send-text", "q")
            proc.wait(timeout=5)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == "__main__":
    main()
    main(fallback=True)
