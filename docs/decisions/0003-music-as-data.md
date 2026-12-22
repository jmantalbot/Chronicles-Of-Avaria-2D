# 0003: Music as data

**Date:** 2026-12-21. **Status:** accepted.

## Context
Each place and battle needs its own looping, 8-bit, medieval-sounding tune. Tunes should be easy to change, or to replace with real recordings.

## Decision
Scores live in `data/music.json`. `tools/compose.py` turns them into `assets/music/<name>.wav`, which are committed. The game only plays the files (`game/engine/music.py`).

- **A score:** `bpm` (quarter notes), `steps` (eighth notes in a bar), `form` (which parts, in order, e.g. `AABA`), and the parts `A` and `B`. Each bar is `[chord, tune]`, and the tune is `note:steps`, e.g. `"D5:3 E5:1 F5:2"` (`-` is a rest).
- **Backing:** `chords`, `bass` and `drums` are one-bar patterns, split evenly over the bar. Digits pick a chord note (0 root, 1 third, 2 fifth, 3 octave), `*` the whole chord, `-` holds, `.` is silence. Drums: `k` kick, `s` snare, `h` hat, `t` tom, `a` anvil.
- **Sound:** `lead` and `chord_wave` are a pulse width (0.125 to 0.5) or `"triangle"`; `echo`, `pluck`, `volume`.
- **Where it plays:** a map's `"music"` is a tune, or a list of `{"play": tune, "if": flags}` where the first that fits plays. A story step `{"music": tune}` overrides it until the next map.

## Why
- Everything is original, and needs no sound library or extra dependency.
- Rendering beforehand keeps the game's frame rate steady.

## Consequences
- After changing a score, run `.venv\Scripts\python tools/compose.py <name>` and commit the new file.
- The files are plain WAV, about 11 MB in all. A recording saved as `assets/music/<name>.ogg` is used instead, and is far smaller.
