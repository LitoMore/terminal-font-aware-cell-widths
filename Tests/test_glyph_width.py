"""Wire-level client tests on a private pseudoterminal. No GUI required."""

import os
import select
import sys
import termios
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "demo"))
from glyph_width import KEY, Terminal, wcwidth


class QueryClient(unittest.TestCase):
    def setUp(self):
        self.master, self.slave = os.openpty()
        self.addCleanup(os.close, self.master)
        self.addCleanup(os.close, self.slave)
        self.before = termios.tcgetattr(self.slave)
        self.client = Terminal(
            timeout=0.4, input_fd=self.slave, output_fd=self.slave, allow_mux=True
        )

    def tearDown(self):
        restored = termios.tcgetattr(self.slave)
        # Darwin marks pending input for reprocessing when ICANON is restored.
        restored[3] &= ~getattr(termios, "PENDIN", 0)
        self.assertEqual(restored, self.before)

    def respond(self, *values, prefix=b""):
        names = []
        failures = []

        def serve():
            try:
                for value in values:
                    buf = b""
                    while not buf.endswith(b"\x1b\\"):
                        if not select.select([self.master], [], [], 1)[0]:
                            raise TimeoutError("Missing request")
                        buf += os.read(self.master, 2048)
                    self.assertTrue(buf.startswith(b"\x1bP+q"))
                    key = buf[4:-2]
                    names.append(bytes.fromhex(key.decode()).decode())
                    if prefix:
                        os.write(self.master, prefix)
                    if value is False:
                        continue
                    if value is None:
                        os.write(self.master, b"\x1bP0+r" + key + b"\x1b\\")
                    else:
                        frame = (
                            b"\x1bP1+r"
                            + key
                            + b"="
                            + value.encode().hex().encode()
                            + b"\x1b\\"
                        )
                        os.write(self.master, b"k" + frame[:8])
                        time.sleep(0.005)
                        os.write(self.master, frame[8:])
            except (AssertionError, ValueError, OSError) as e:
                failures.append(e)

        worker = threading.Thread(target=serve)
        worker.start()

        def finish():
            worker.join(timeout=2)
            self.assertFalse(worker.is_alive())
            if failures:
                raise failures[0]

        self.addCleanup(finish)
        return names

    def test_batch_and_refresh(self):
        names = self.respond("1", "1,2,7,17", "6")
        self.assertTrue(self.client.supports_glyph_width())
        self.assertEqual(self.client.glyph_widths("A中\uea76\uea7aA"), [1, 2, 7, 17, 1])
        self.assertEqual(self.client.glyph_width("\uea76"), 6)
        self.assertEqual(names[0], KEY)
        self.assertRegex(names[1], rf"^{KEY}:1:[0-9a-f]{{8}}:41,4e2d,ea76,ea7a$")
        self.assertEqual(self.client.take_input(), b"kkk")
        self.assertEqual(self.client.take_input(), b"")

    def test_split(self):
        chars = [chr(0xE000 + i) for i in range(65)]
        names = self.respond(",".join(["64"] * 64), "1")
        self.assertEqual(self.client.glyph_widths(chars), [64] * 64 + [1])
        self.assertEqual(len(names), 2)

    def test_fallback(self):
        self.respond(None, "7", "1,65", "1,bad")
        for status in [
            "unsupported",
            "invalid reply",
            "invalid reply",
            "invalid reply",
        ]:
            self.assertEqual(
                self.client.glyph_widths("A中"), [wcwidth("A"), wcwidth("中")]
            )
            self.assertEqual(self.client.status, status)

    def test_stale_reply_and_user_input(self):
        stale = KEY + ":1:11111111:ea76"
        late = b"\x1bP1+r" + stale.encode().hex().encode() + b"=39\x1b\\"
        with patch("glyph_width.secrets.token_hex", return_value="22222222"):
            self.respond("7", prefix=late)
            self.assertEqual(self.client.glyph_width("\uea76"), 7)
        self.assertEqual(self.client.take_input(), late + b"k")

    def test_fallback_for_entire_layout(self):
        chars = [chr(0xE000 + i) for i in range(65)]
        self.respond(",".join(["64"] * 64), None)
        self.assertEqual(self.client.glyph_widths(chars), list(map(wcwidth, chars)))
        self.assertEqual(self.client.status, "unsupported")

    def test_unkeyed_rejection(self):
        self.respond(False, prefix=b"\x1bP0+r\x1b\\")
        self.assertFalse(self.client.supports_glyph_width())
        self.assertEqual(self.client.status, "unsupported")

    def test_timeout(self):
        self.client.timeout = 0.03
        self.assertEqual(self.client.glyph_width("A"), 1)
        self.assertEqual(self.client.status, "timeout")

    def test_invalid_and_mux(self):
        for bad in ("", "ab", "\n", "\x1b", "\x7f", "\x9b", "\ud800"):
            with self.assertRaises(ValueError):
                self.client.glyph_width(bad)
        self.assertEqual(self.client.glyph_widths([]), [])
        with patch.dict(os.environ, TMUX="test"):
            self.client.allow_mux = False
            self.assertEqual(self.client.glyph_width("A"), 1)
            self.assertEqual(self.client.status, "multiplexer")
        self.assertFalse(select.select([self.master], [], [], 0)[0])

    def test_no_tty(self):
        with open(os.devnull, "wb") as output:
            terminal = Terminal(output_fd=output.fileno())
            self.assertEqual(terminal.glyph_width("中"), wcwidth("中"))
            self.assertEqual(terminal.status, "no tty")


if __name__ == "__main__":
    unittest.main()
