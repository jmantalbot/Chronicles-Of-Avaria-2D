# 0007: Dungeons

**Date:** 2026-12-31. **Status:** accepted.

## Context
Words are dear and MP is scarce (ADR 0006), but roads roll random fights and are crossed in two or three, so none of it was felt. The author asked for longer stretches of fighting where resources matter, at the Hinshawt Volcano and on the way from the village to the golden bridge.

## Decision
- A dungeon is a set of maps with the same `"dungeon"` name. Both stand on the story's path: **the Ice Caves** (Chapter VII, `ice_*`) and **the volcano** (Chapter XI, `volcano_mouth`, `fire_gallery`, `furnace`, `fire_flows`, `mountain_heart`).
- **Foes stand in the open.** An NPC with `"foes"` fights whoever comes next to it; `"paces"` has it walk about. There are no random fights. Some foes block the way on, and some guard a side room with a chest and can be left alone.
- **The beaten stay down until the party leaves** (`GameState.beaten`, saved). Chests, shortcuts and beaten bosses are story flags, and stay for good.
- **One fire a visit** (`"fire"` on the map): all HP, but only half of the missing MP.
- **The party can walk out at any time.** Losing wakes it outside (`"dungeon"` in `data/defeat.json`). A boss is a story battle with `"fall": true`, so its scene can be started again.
- **Each dungeon has a puzzle room**, both placeholders until the author has better ideas. The Mirror (`ice_mirror`): a tile with `"slides"` carries the party on until something stops it. The Flows (`fire_flows`): a boulder in a map's `"plugs"` flips the flags it `"turns"`, and the map's `changes` show them as lava or crust. Neither can trap anyone, and the flows stay as they were left.
- **Items and healing moves work from the pause menu**, at their usual price. It never raises the fallen: only a fire or leaving does. Out there a word never draws on the body: with no turn to lose, healing yourself for HP would be free.

## Consequences
- The party leaves its horses outside. A map's `"horses"` can now be a list, and the first entry that applies counts.
- The switchbacks' road is buried partway up, and the eruption waits for the volcano's queen. Anyone skipping ahead by chapter is unaffected.
- A new dungeon needs maps, foes and two boss scenes, and no code.
- Foes give little XP each, because there are many: a dungeon is worth about one level.
- Tuned by simulating whole runs: a party that plays well, rests and uses its bag gets through the volcano about 60 to 80% of the time, and the Ice Caves 75 to 95%. With neither rest nor items it almost never does.
