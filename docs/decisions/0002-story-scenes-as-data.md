# 0002: Story scenes as data

**Date:** 2026-12-21. **Status:** accepted.

## Context
The story needs cutscenes, characters who move about as it unfolds, doors that open later, and battles the player is meant to lose. Dialogue and names must live in `data/`, not in Python.

## Decision
Each chapter is a JSON file in `data/story/`: a list of scenes the overworld plays. Progress is a set of flags in `GameState`.

A scene plays once, when its trigger happens and its flags allow:

```json
{"id": "raid", "on": {"enter": "beach"}, "if": ["betrothed"], "unless": [], "do": [ ...steps ]}
```

- **Triggers (`on`):** `{"enter": map}`, `{"talk": npc name}`, `{"step": map, "at": [[x, y], ...]}`.
- **Flags:** a scene's `id` becomes a flag as it starts. `if` and `unless` work the same on scenes, NPCs, warps and `data/defeat.json`. A warp whose flags aren't met says its `closed` lines instead.
- **Steps (`do`):** `say` (with `by`), `card`, `warp` (with `at`, `facing`), `set`, `party`, `goal`, `italos`, `give`, `heal`, `losing_battle`, `sparring`, and the staging steps below.
  - `{"walk": name, "path": ["left", "down"]}` moves someone a tile at a time; `{"turn": name, "to": "up"}`; `{"pause": seconds}`.
  - `{"act": name, "pose": "rummage" or "strain", "for": seconds}`; `{"carry": name, "sword": true or false}`; `{"wear": party id, "look": {...}}` changes how a member is drawn from then on.
  - `losing_battle`: enemy ids. When they fall, the `then` group arrives with the line `more`, again and again; `defeat` is the closing line. Items used are given back.
  - `sparring`: enemy ids, with `lessons` (each a command to `do` and the lines to `say` first) and `end` lines. Only the lesson's command can be chosen.
- **Cutting to a new place:** `warp`, then `card`: the card shows before the map fades in.
- **Doors:** a warp on a solid tile is taken by facing it and pressing confirm.

## Why
- Chapters can be written and reviewed without touching code, and a test checks every id they mention.
- Small enough to read in one sitting. It has no branches or variables because the story so far is linear.

## Consequences
- A save file must include `flags`, `goal` and `away`.
- A walk that would run into something raises an error, so `tests/test_smoke.py` and `tests/test_chapter_2.py` catch it by playing the story.
- Prefer staging to narration: show it if a step can.
