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

- **Triggers (`on`):** `{"enter": map}`, `{"talk": npc name}`, `{"step": map, "at": [[x, y], ...]}`, `{"look": map, "at": [[x, y], ...]}` (facing one of those tiles and pressing confirm: a door, an arch, a cup).
- **Flags:** a scene's `id` becomes a flag as it starts. `if` and `unless` work the same on scenes, NPCs, warps and `data/defeat.json`. A warp whose flags aren't met says its `closed` lines instead.
- **Steps (`do`):** `say` (with `by`), `card`, `warp` (with `at`, `facing`), `set`, `party`, `goal`, `italos`, `give`, `heal`, `battle`, `losing_battle`, `sparring`, `learn`, `armour`, `music`, `companions`, and the staging steps below.
  - `{"walk": name, "to": [x, y]}` finds the way round walls and people (or give a `path` of directions). `"run": true` hurries; `"wait": false` lets the scene carry on meanwhile.
  - `{"glide": [names], "by": [tiles right, tiles down], "for": seconds}` carries people and boats over any ground. `{"place": name, "at": [x, y]}` puts someone somewhere at once.
  - `{"mount": name, "on": animal}` climbs onto an NPC animal (`"on": null, "at": [x, y]` gets down); the ride carries on through a `warp`, and `"run": true` gallops. A `glide` with `"leap": pixels` jumps in an arc.
  - `{"toss": name, "to": [x, y], "skips": 3}` throws a stone (`"star": true`: a sea star).
  - A name is a character's, or an NPC's `id` where several share a name. `{"turn": name, "to": "up"}`; `{"pause": seconds}`.
  - `{"act": name, "pose": ..., "for": seconds}`: `rummage`, `strain`, `struggle`, `sit`, `weep`, `wade`, `fly` (the dove), `fallen`, or `wait` (stay put while the leader moves). Without `for` it holds until `"pose": null`. NPCs can start with a `pose`; `{"carry": name, "sword": true, false, "white" or "black"}`; `{"weapon": id, "equip": party id}` gives a weapon from `data/weapons.json` (`equip` is optional).
  - `{"learn": Eldera word, "who": party id}` adds it to their spells; `{"armour": id, "equip": party id}` puts on armour or a shield from `data/armour.json` (its `slot` says which).
  - `{"hear": text, "by": who}` shows words that pass by themselves, without a box to close. The speaker need not be there.
  - `{"trial": [steps], "moved": [lines]}` plays steps that must be endured standing still: press any direction and everyone goes back to their places, `moved` is said, and it starts over. Use `hear` in it, not `say`.
  - `{"plain": name}` dresses a party member as they were at home, until the next map. For memories.
  - `{"picture": name, "drift": [right, down]}` melts from the map into a full-screen picture, which drifts that many pixels (up to 40 by 20) as the scene plays on over it. Another melts into the next; `{"picture": null}` goes back to the map. The picture is `assets/pictures/<name>.png`, and `data/pictures.json` names how its light moves (`fire`, `northern_lights` or `null`). Keep them for the moments that matter most.
  - `{"shake": seconds}` makes the ground tremble, holding the scene for that long.
  - `{"flash": seconds}` whites out the screen and fades back, holding the scene for that long.
  - `{"companions": [ids]}` sets who walks behind the party without fighting (`data/companions.json`). Whoever joins or leaves in the middle of a scene does so where they stand, taking the place of the NPC of the same name: so change the party first, then `set` the flag that removes the NPC.
  - `battle`: enemy ids. Won or lost (`defeat` is the closing line), the story goes on, and a beaten party is rested. So write the next line to fit both.
  - A boss is a `battle` with `"again": [lines]`: it must be won. A beaten party is rested, gets its items back, hears the lines, can spend points or change swords in the pause menu, and fights again. Bosses in `data/enemies.json` have a `"heavy"` blow, `{"every": turns, "power", "warning", "text"}`: they spend the turn before it gathering themselves, so there is time to defend. Give them less speed than whoever fights them, or the blow can fall before the player's turn.
  - Any of the three battle steps takes `"who": [party ids]`: only they fight, and they start it rested. Nobody can flee from the story.
  - `losing_battle`: enemy ids. When they fall, the `then` group arrives with the line `more`, again and again; `defeat` is the closing line. Items used are given back.
  - `sparring`: enemy ids, with `lessons` (each a command to `do` and the lines to `say` first) and `end` lines. Only the lesson's command can be chosen.
- **Maps that change:** `"horses": {"if": flags}` puts the party on horseback there (`"riders": [ids]`: only those), `"changes": [{"if": flags, "tiles": [[x, y, tile]]}]` swaps tiles as soon as the story sets the flags (`"swap": {"volcano": "eruption"}` swaps every one), `"weather"` is `snow`, `storm`, `ash`, `rain` or `null`, and `"day": {"if": flags}` brings daylight through the windows, as `"night": {"if": flags}` brings the dark. On a map with `"flying": true` whoever leads is in the air, and only the edge of the map stops them.
- **Guards:** an NPC with `"watch": [facings]` looks each way in turn, and its lantern lights what it sees. Anyone seen goes back to the first of the map's `"caught": [{"if": flags, "pos", "facing", "lines"}]` that fits: somewhere no guard can see, with the way on still open. A map's `"unseen": {"if": flags}` hides the party there, by a word. An entry in `changes` can set `"weather"` too.
- **Carried companions:** one with `"worn"` in `data/companions.json` doesn't walk behind. `worn` is added to the leader's look (a serpent about his shoulders, a girl in his arms).
- **Whose horse is whose** is in `data/horses.json`.
- **The party** walks behind whoever leads, and a scene can move them by name. Anyone holding a pose stays where they are.
- **Cutting to a new place:** `warp`, then `card`: the card shows before the map fades in.
- **Doors:** a warp on a solid tile is taken by facing it and pressing confirm.

## Why
- Chapters can be written and reviewed without touching code, and a test checks every id they mention.
- Small enough to read in one sitting. It has no branches or variables because the story so far is linear.

## Consequences
- A save file must include `flags`, `goal` and `away` (ADR 0004).
- Steps that change only the state live in `GameState.apply`, so `game/jump.py` can replay them to start at any scene.
- A walk that would run into something raises an error, so `tests/test_smoke.py` and `tests/test_chapter_2.py` catch it by playing the story.
- Whoever speaks must be on the map: `tests/test_chapter_2.py` checks every line. A letter speaks as "Amelia's letter".
- Prefer staging to narration: show it if a step can.
