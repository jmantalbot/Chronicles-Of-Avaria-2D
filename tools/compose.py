"""Play the scores in data/music.json on a pretend sound chip, into assets/music/*.wav.

    .venv\\Scripts\\python tools/compose.py            every tune
    .venv\\Scripts\\python tools/compose.py inn home   only these

Two pulse waves (the tune and the chords), a triangle bass and noise drums, like the
handhelds of the time. See docs/decisions/0003-music-as-data.md for how a score is written.
Each file loops without a seam: notes and echoes that run past the end come round to the start.
"""
import json
import math
import random
import sys
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RATE = 22050
NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
TABLE = 512
_tables = {}


def pitch(name):
    """'F#5' as a MIDI number."""
    return NOTES[name[0]] + {"#": 1, "b": -1}.get(name[1:2], 0) + 12 * (int(name[-1]) + 1)


def chord(name):
    """The root (0-11) and the steps above it: 'Dm', 'Bb', 'A'."""
    minor = name.endswith("m")
    root = name[:-1] if minor else name
    return (NOTES[root[0]] + {"#": 1, "b": -1}.get(root[1:2], 0)) % 12, (0, 3 if minor else 4, 7, 12)


def table(shape, freq):
    """One cycle of a wave with only the overtones this pitch has room for, so high notes don't hiss."""
    top = max(1, min(40, int(9000 / freq)))
    key = (shape, top)
    if key not in _tables:
        out = [0.0] * TABLE
        for n in range(1, top + 1):
            if shape == "triangle":
                amp = 0 if n % 2 == 0 else (8 / math.pi ** 2) / n ** 2
            else:
                amp = 4 / (n * math.pi) * math.sin(n * math.pi * shape) * (1 - n / (top + 1)) ** 0.5
            for i in range(TABLE):
                out[i] += amp * math.cos(math.tau * n * i / TABLE)
        _tables[key] = out
    return _tables[key]


def note(buf, start, length, midi, shape, volume, pluck=0.0, vibrato=False):
    freq = 440 * 2 ** ((midi - 69) / 12)
    wave_, step = table(shape, freq), freq * TABLE / RATE
    n, size = int(length * RATE), len(buf)
    release = min(int(0.05 * RATE), n // 3)
    at, phase = int(start * RATE), 0.0
    for i in range(n):
        t = i / RATE
        env = min(1.0, i / 90) * min(1.0, (n - i) / release)
        env *= math.exp(-t * pluck) if pluck else 0.72 + 0.28 * math.exp(-t * 7)
        bend = 1 + 0.0045 * math.sin(t * 34) * min(1.0, (t - 0.22) * 4) if vibrato and t > 0.22 else 1
        phase = (phase + step * bend) % TABLE
        buf[(at + i) % size] += wave_[int(phase)] * env * volume


def drum(buf, start, kind, volume, rng):
    at, size = int(start * RATE), len(buf)
    length = {"k": 0.16, "t": 0.26, "s": 0.13, "h": 0.04, "a": 0.4}[kind]
    phase = held = 0.0
    for i in range(int(length * RATE)):
        t = i / RATE
        if kind in "kt":
            phase += ((150 if kind == "k" else 105) * math.exp(-t * (26 if kind == "k" else 9)) + 44) / RATE
            v = math.sin(math.tau * phase) * math.exp(-t * (18 if kind == "k" else 11)) * 1.5
        elif kind == "a":  # a hammer on an anvil
            v = (math.sin(t * 13100) + math.sin(t * 18730) * 0.7) * math.exp(-t * 14) * 0.4
        else:
            if i % (2 if kind == "h" else 3) == 0:
                held = rng.uniform(-1, 1)
            v = held * math.exp(-t * (70 if kind == "h" else 26)) * (0.4 if kind == "h" else 0.9)
        buf[(at + i) % size] += v * volume


def spread(pattern, bar):
    """The struck steps of a one-bar pattern: (symbol, start, length). '-' holds, '.' is silence."""
    cell = bar / len(pattern)
    for i, ch in enumerate(pattern):
        if ch not in "-.":
            held = 1
            while i + held < len(pattern) and pattern[i + held] == "-":
                held += 1
            yield ch, i * cell, held * cell


def render(name):
    score = json.loads((ROOT / "data" / "music.json").read_text(encoding="utf-8"))[name]
    step, steps = 60 / score["bpm"] / 2, score["steps"]
    bar = step * steps
    bars = [b for part in score["form"] for b in score[part]]
    buf = [0.0] * int(bar * len(bars) * RATE)
    rng = random.Random(name)
    for n, (name_, tune) in enumerate(bars):
        at = n * bar
        root, tones = chord(name_)
        for token in tune.split():
            p, length = token.split(":")
            if p != "-":
                note(buf, at, int(length) * step * 0.96, pitch(p), score["lead"], score.get("volume", 0.3),
                     score.get("pluck", 0), True)
            at += int(length) * step
        for ch, t, length in spread(score["chords"], bar):
            for tone in tones[:3] if ch == "*" else [tones[int(ch)]]:
                low = root + 48 + tone + (12 if root < 5 else 0)
                note(buf, n * bar + t, length, low, score.get("chord_wave", 0.25), 0.13 if ch != "*" else 0.08,
                     score.get("chord_pluck", 3))
        for ch, t, length in spread(score["bass"], bar):
            note(buf, n * bar + t, length * 0.95, root + 36 + tones[int(ch)], "triangle", 0.42)
        for ch, t, _ in spread(score.get("drums", "."), bar):
            drum(buf, n * bar + t, ch, 0.3, rng)
    echo = score.get("echo", 0)
    if echo:
        gap, size = int(step * 3 * RATE), len(buf)
        dry = list(buf)
        for i in range(size):
            buf[i] += echo * dry[i - gap] + echo * echo * dry[i - 2 * gap]
    peak = max(map(abs, buf))
    with wave.open(str(ROOT / "assets" / "music" / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(1)
        f.setframerate(RATE)
        f.writeframes(bytes(int(128 + 124 * v / peak) for v in buf))
    return f"{name}: {len(buf) / RATE:.0f}s"


if __name__ == "__main__":
    names = sys.argv[1:] or list(json.loads((ROOT / "data" / "music.json").read_text(encoding="utf-8")))
    with ProcessPoolExecutor(max_workers=6) as pool:
        for line in pool.map(render, names):
            print(line)
