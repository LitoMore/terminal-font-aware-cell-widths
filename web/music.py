# /// script
# requires-python = ">=3.13"
# dependencies = ["numpy==2.5.5"]
# ///
"""Render the three original Sideband miniatures. Requires FFmpeg with libmp3lame."""

import json
import subprocess
from pathlib import Path

import numpy as np

OUT = Path(__file__).parent / "site" / "music"
RATE = 44100
LEVELS_PER_SECOND = 24
TAU = 2 * np.pi

# Four bars of harmony, bass roots and a lead phrase in MIDI pitches.
SCORES = [
    (
        "Tidal Light",
        90,
        [
            (38, [57, 61, 64, 66], [73, 76, 78, 0, 81, 78, 76, 0]),
            (42, [57, 61, 64, 68], [0, 73, 69, 0, 68, 69, 73, 0]),
            (43, [59, 62, 66, 69], [71, 0, 74, 78, 81, 0, 83, 81]),
            (45, [55, 59, 62, 64], [76, 74, 0, 71, 69, 0, 0, 0]),
        ],
    ),
    (
        "Night Crossing",
        120,
        [
            (37, [56, 59, 63, 64], [76, 0, 75, 0, 71, 73, 0, 68]),
            (33, [56, 59, 61, 64], [0, 69, 73, 76, 80, 0, 76, 0]),
            (40, [56, 59, 63, 66], [83, 80, 0, 78, 0, 76, 75, 0]),
            (35, [54, 59, 61, 63], [71, 0, 78, 0, 75, 0, 71, 75]),
        ],
    ),
    (
        "Far From Shore",
        72,
        [
            (41, [57, 60, 64, 67], [0, 76, 0, 0, 72, 0, 69, 0]),
            (36, [55, 59, 62, 64], [67, 0, 0, 71, 0, 72, 0, 0]),
            (38, [53, 57, 60, 64], [69, 72, 0, 0, 76, 0, 77, 0]),
            (34, [53, 57, 60, 62], [74, 0, 0, 69, 0, 65, 0, 0]),
        ],
    ),
]


def render(index, bpm, bars):
    rng = np.random.default_rng(701 + index)
    beat = 60 / bpm
    duration = round(64 * beat) + 3
    mix = np.zeros((duration * RATE, 2))
    night, slow = index == 1, index == 2

    def note(at, pitch, length, level, pan=0, voice="keys"):
        start = round(at * beat * RATE)
        dst = mix[start : start + round(length * beat * RATE)]
        t = np.arange(len(dst)) / RATE
        phase = TAU * 440 * 2 ** ((pitch - 69) / 12) * t
        attack, release = 0.008, 0.14
        if voice == "pad":
            attack, release = 0.40, 0.85
            sound = (np.sin(phase * 0.998) + np.sin(phase * 1.002)) * 0.5
            sound += 0.19 * np.sin(phase * 2.001)
        elif voice == "bass":
            sound = np.sin(phase) + 0.32 * np.sin(phase * 2) + 0.1 * np.sin(phase * 3)
            sound *= np.exp(-t * 0.9)
            release = 0.07
        elif voice == "kick":
            attack = 0.002
            sound = np.sin(TAU * (51 * t + 3.3 * (1 - np.exp(-t * 42)))) * np.exp(
                -t * 10
            )
        elif voice in ("hat", "rim"):
            attack = 0.001
            noise = rng.standard_normal(len(t))
            if voice == "hat":
                sound = np.diff(noise, prepend=0) * np.exp(-t * 49) * 0.35
            else:
                sound = (0.55 * noise + np.sin(TAU * 192 * t)) * np.exp(-t * 21)
        else:
            bell = voice == "bell"
            depth = (1.1 if night else 0.55) * np.exp(-t * 6)
            sound = np.sin(phase + depth * np.sin(phase * (3.01 if bell else 2)))
            if bell:
                sound += 0.21 * np.sin(phase * 2.003) * np.exp(-t * 2)
            sound *= np.exp(-t * (0.95 if slow else 2.4))
        envelope = np.clip(
            np.minimum(t / attack, (len(dst) / RATE - t) / release), 0, 1
        )
        dst += (level * envelope * sound)[:, None] * np.sqrt([1 - pan, 1 + pan])

    for bar in range(16):
        root, chord, melody = bars[bar % 4]
        at = bar * 4
        for i, pitch in enumerate(chord):
            pan = (-0.56, 0.36, -0.23, 0.55)[i]
            note(at + 0.02 * i, pitch, 5.1, 0.045 if not slow else 0.075, pan, "pad")
            if not night:
                note(at + i * 0.037, pitch, 2.7, 0.065, pan)
        if night:
            for j in range(8):
                note(at + j * 0.5, root + (12 if j % 2 else 0), 0.46, 0.19, 0, "bass")
                note(
                    at + j * 0.5 + 0.25,
                    chord[[0, 2, 1, 3, 2, 1, 0, 1][j]] + 12,
                    0.36,
                    0.06,
                    (-1) ** j * 0.48,
                )
        else:
            note(at, root, 3.9 if slow else 1.7, 0.21, 0, "bass")
            if not slow:
                note(at + 1.77, root + 7, 0.67, 0.14, 0, "bass")
                note(at + 2.55, root + 12, 1.28, 0.15, 0, "bass")
        for j, pitch in enumerate(melody):
            if not pitch or (bar < 4 and j % 2 == 1 and night):
                continue
            if bar >= 12 and j >= 4:
                continue
            off = j / 2 + (0.055 if j % 2 and index == 0 else 0)
            note(at + off, pitch, 2.2 if slow else 1.15, 0.133, 0.11, "bell")
            if 8 <= bar < 12:
                note(at + off + 0.75, pitch - 12, 1.5, 0.076, -0.45)
        if slow:
            for j in range(4):
                note(at + j + 0.45, chord[j] + 12, 2.8, 0.055, 0.6 * (-1) ** j)
        elif 2 <= bar < 15:
            for j in [0, 1, 2, 3] if night else [0, 1.75, 2.5]:
                note(at + j, 0, 0.65, 0.33, 0, "kick")
            for j in (1, 3):
                note(at + j + 0.018, 0, 0.45, 0.13, 0.1, "rim")
            for j in range(8):
                note(
                    at + j / 2 + (0.045 if not night and j % 2 else 0),
                    0,
                    0.26,
                    0.076 if j % 2 else 0.035,
                    -0.24,
                    "hat",
                )
    # Resolve the phrase and give the stereo echoes room to decay.
    for i, pitch in enumerate(bars[0][1]):
        note(64 + i * 0.04, pitch, 5, 0.075, 0.3 * (-1) ** i)
    for delay, gain in (
        (0.75 * beat, 0.18),
        (0.053, 0.12),
        (0.089, 0.1),
        (1.5 * beat, 0.08),
    ):
        n = round(delay * RATE)
        mix[n:] += mix[:-n, ::-1] * gain
    mix[-2 * RATE :] *= np.linspace(1, 0, 2 * RATE)[:, None]
    return 0.84 * np.tanh(mix * 1.48)


def spectrum(samples):
    """Measure 25 fixed bands per frame, one for each shared glyph boundary."""
    size = 4096
    window = np.hanning(size)
    # Log-like spacing with enough room for a frequency bin in the lowest band.
    edges = np.geomspace(100, 6060, 26) - 60
    cuts = np.round(edges * size / RATE).astype(int)
    padded = np.pad(samples, ((size // 2, size // 2), (0, 0)))
    count = len(samples) * LEVELS_PER_SECOND // RATE
    power = np.empty((count, 25))
    for frame in range(count):
        start = frame * RATE // LEVELS_PER_SECOND
        fft = np.fft.rfft(padded[start : start + size] * window[:, None], axis=0)
        bins = (2 * np.abs(fft) / window.sum()) ** 2
        power[frame] = np.add.reduceat(bins.mean(axis=1), cuts)[:-1]
    db = 10 * np.log10(np.maximum(power, 1e-12))
    # Let quiet harmonics register without bringing the noise floor into view.
    ceiling = np.maximum(-42, np.percentile(db, 98, axis=0))
    heights = np.clip(9 + (db - ceiling) / 4, 0, 9)
    for i in range(1, count):
        heights[i] = np.maximum(heights[i], heights[i - 1] * 0.76)
    return ["".join(map(str, row)) for row in heights.round().astype(int)]


def main():
    OUT.mkdir(exist_ok=True)
    tracks = []
    for i, (title, bpm, bars) in enumerate(SCORES):
        samples = render(i, bpm, bars)
        path = OUT / (title.lower().replace(" ", "-") + ".mp3")
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "f32le",
                "-ar",
                str(RATE),
                "-ac",
                "2",
                "-i",
                "pipe:0",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "112k",
                "-metadata",
                "title=" + title,
                "-metadata",
                "artist=Sideband",
                str(path),
            ],
            input=samples.astype("<f4").tobytes(),
            check=True,
        )
        tracks.append(
            {
                "title": title,
                "seconds": len(samples) // RATE,
                "rate": LEVELS_PER_SECOND,
                "spectrum": spectrum(samples),
            }
        )
    (OUT / "tracks.json").write_text(json.dumps(tracks, indent=2) + "\n")


if __name__ == "__main__":
    main()
