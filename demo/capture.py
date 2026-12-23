"""Capture the five gallery screens using an isolated, short-lived kitty instance."""

import subprocess
import tempfile
import time
from pathlib import Path

from gallery import CHARS, PAGES

ROOT = Path(__file__).resolve().parents[1]
KITTEN = ROOT / "kitty/kitty/launcher/kitten"


def capture():
    with tempfile.TemporaryDirectory(prefix="gallery-", dir="/tmp") as tmp:
        sock = Path(tmp) / "kitty.sock"
        address = f"unix:{sock}"

        def remote(*args):
            return subprocess.check_output(
                [KITTEN, "@", "--to", address, *args], text=True, timeout=5
            )

        def wait_for(marker):
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and proc.poll() is None:
                if sock.exists() and marker in remote("get-text"):
                    time.sleep(0.12)
                    return
                time.sleep(0.08)
            raise RuntimeError(f"Gallery did not display {marker!r}")

        proc = subprocess.Popen(
            [
                ROOT / "demo.command",
                "--gallery",
                "--start-as=minimized",
                f"--listen-on={address}",
                "-o",
                "allow_remote_control=socket-only",
            ],
            cwd=ROOT,
        )
        try:
            wait_for("Rainbow Style")
            markers = {
                "powerlevel10k": "Lean Style",
                "borders": "65 columns",
                "agents": "Agent console",
                "game": "SPACE TO LAUNCH",
                "player": "SILENT PREVIEW",
            }
            for index, page in enumerate(PAGES, 1):
                marker = markers[page]
                remote("send-text", str(index))
                wait_for(marker)
                dest = ROOT / "docs" / (page + ".png")
                remote("screenshot", str(dest))
                print(f"Captured {dest.name}")
                if page == "powerlevel10k":
                    remote("send-text", "t")
                    wait_for("v1.26.0")
                    remote("send-text", "t")
                    wait_for("~/src")
                elif page == "borders":
                    remote("send-text", "t")
                    wait_for("Circuit")
                    remote("screenshot", str(ROOT / "docs/circuit.png"))
                    print("Captured circuit.png")
                    remote("send-text", "t")
                    wait_for("Gothic")
                    remote("send-text", "+")
                    wait_for("66 columns")
                    remote("send-text", "t")
                    wait_for("Modular")
                elif page == "agents":
                    remote("send-text", "k")
                    wait_for("All four checksums")
                    remote("send-text", "--", "-" * 13)
                    wait_for("65 columns")
                elif page == "game":
                    remote("send-text", "g")
                    wait_for("GLYPH MAP")
                    remote("screenshot", str(ROOT / "docs/game-grid.png"))
                    print("Captured game-grid.png")
                    for state in (1, 2, 0):
                        remote("send-text", "e")
                        wait_for(CHARS[f"engine{state}r8Box"])
                    remote("send-text", "g")
                    wait_for("SPACE TO LAUNCH")
                    remote("send-text", "b")
                    wait_for("BONE WYRM")
                    remote("send-text", "b")
                    wait_for("SUN EATER")
                    # Move into the ten-column engine lane before launching.
                    remote("send-text", "a" * 11 + " ")
                    wait_for(CHARS["engine1r8"])
                    remote("send-text", " ")
                    wait_for(CHARS["engine2r8"])
                    remote("screenshot", str(ROOT / "docs/engine-offline.png"))
                    print("Captured engine-offline.png")
                    remote("send-text", "p")
                    wait_for("PAUSED")
                else:
                    remote("send-text", "j")
                    wait_for("SIDE A   /   02")
            remote("send-text", "\t")
            wait_for("Lean Style")
            remote("send-text", "q")
            proc.wait(timeout=5)
        finally:
            # Limit cleanup to the launcher we started, even after a failed assertion.
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == "__main__":
    capture()
