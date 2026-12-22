"""Synchronous POSIX reference client for the experimental Kitty XTGETTCAP key."""

import ctypes
import math
import os
import re
import secrets
import select
import sys
import termios
import time
import tty

KEY = "kitty-query-glyph_width"
LIMIT = 64
_wcwidth = ctypes.CDLL(None).wcwidth
_wcwidth.argtypes = [ctypes.c_wchar]
_wcwidth.restype = ctypes.c_int


def wcwidth(char):
    """Local libc estimate, using the process's LC_CTYPE locale."""
    return _wcwidth(char)


def validate(char):
    if not isinstance(char, str) or len(char) != 1:
        raise ValueError("Expected one Unicode scalar per item")
    cp = ord(char)
    if cp < 32 or 127 <= cp <= 159 or 0xD800 <= cp <= 0xDFFF:
        raise ValueError("Controls and surrogates are not glyphs")


def request(name):
    return b"\x1bP+q" + name.encode("ascii").hex().encode("ascii") + b"\x1b\\"


class Terminal:
    """Use with exclusive ownership of terminal input. Drain take_input() after calls."""

    def __init__(self, timeout=0.35, *, input_fd=0, output_fd=1, allow_mux=False):
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("Expected a finite positive timeout")
        self.timeout = timeout
        self.input_fd = input_fd
        self.output_fd = output_fd
        self.allow_mux = allow_mux
        self.status = "idle"
        self._pending = bytearray()

    def take_input(self):
        """Return other input read alongside the reply, including keystrokes."""
        data = bytes(self._pending)
        self._pending.clear()
        return data

    def _exchange(self, name):
        i, o = self.input_fd, self.output_fd
        if not os.isatty(i) or not os.isatty(o):
            self.status = "no tty"
            return None
        if not self.allow_mux and (
            os.getenv("TMUX")
            or os.getenv("STY")
            or os.getenv("TERM", "").startswith(("tmux", "screen"))
        ):
            self.status = "multiplexer"
            return None
        packet = request(name)
        key = packet[4:-2]
        pattern = re.compile(rb"\x1bP([01])\+r" + key + rb"(?:=([^\x1b]*))?\x1b\\")
        buf = bytearray()
        if o == 1:
            sys.stdout.flush()
        deadline = time.monotonic() + self.timeout
        old = termios.tcgetattr(i)
        try:
            # TCSAFLUSH would discard keystrokes already waiting in the tty.
            tty.setraw(i, termios.TCSANOW)
            if os.write(o, packet) != len(packet):
                raise OSError("Incomplete terminal write")
            while len(buf) < 16384:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not select.select([i], [], [], remaining)[0]:
                    self.status = "timeout"
                    return None
                chunk = os.read(i, 4096)
                if not chunk:
                    self.status = "disconnected"
                    return None
                buf.extend(chunk)
                match = pattern.search(buf)
                if match is None:
                    # xterm can reject an unknown capability without echoing its key.
                    negative = b"\x1bP0+r\x1b\\"
                    if negative in buf:
                        buf = buf.replace(negative, b"", 1)
                        self.status = "unsupported"
                        return None
                    continue
                flag, payload = match.groups()
                del buf[match.start() : match.end()]
                if flag == b"0":
                    self.status = "unsupported"
                    return None
                self.status = "invalid reply"
                if not payload or not re.fullmatch(
                    rb"(?:[0-9a-fA-F]{2}){1,191}", payload
                ):
                    return None
                return bytes.fromhex(payload.decode("ascii"))
            self.status = "input limit"
            return None
        finally:
            self._pending.extend(buf)
            termios.tcsetattr(i, termios.TCSANOW, old)

    def supports_glyph_width(self):
        """Optional version probe. A successful data request also confirms support."""
        if self._exchange(KEY) != b"1":
            return False
        self.status = "supported"
        return True

    def glyph_width(self, char):
        return self.glyph_widths([char])[0]

    def glyph_widths(self, chars):
        """One request per 64 distinct scalars. No measurements survive a call."""
        chars = list(chars)
        for char in chars:
            validate(char)
        unique = list(dict.fromkeys(chars))
        widths = {}
        for start in range(0, len(unique), LIMIT):
            batch = unique[start : start + LIMIT]
            codes = ",".join(f"{ord(char):x}" for char in batch)
            answer = self._exchange(f"{KEY}:1:{secrets.token_hex(4)}:{codes}")
            parts = answer.split(b",") if answer else []
            if len(parts) != len(batch) or any(
                not re.fullmatch(rb"[0-9]{1,2}", part) or int(part) > 64
                for part in parts
            ):
                # Keep one consistent source for the entire layout.
                return [wcwidth(char) for char in chars]
            widths.update(zip(batch, map(int, parts)))
        self.status = "query" if chars else "empty"
        return [widths[char] for char in chars]
