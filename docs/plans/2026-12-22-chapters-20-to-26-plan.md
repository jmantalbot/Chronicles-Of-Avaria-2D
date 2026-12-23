# Chapters XX to XXVI: Liva to the end of Book I

## Goal
The rest of Book I: Jason is acknowledged as Emperor in Liva, tames the Leviathan, frees a thief in Koraq, brings Amelia out of Atalanata, and faces the Pirate King.

## Lore
From the manuscript, cut to fit a text box. Spelling follows `glossary.md`.
- The manuscript numbers them XXI to XXVII; the game counts on, XX to XXVI (open question 13).
- Vance is King of Liga, whose capital is Liva. The Leviathan becomes *Serpirca*; Ziz is Amptavæen's true form.
- What Amelia suffered stays as restrained as the book's own words. The Pirate King's end is toned down.

## Design
- **Two bosses that must be beaten**, Jason alone against each. Each warns a turn before a heavy blow, so defending matters. Losing means resting and trying again.
- **The dungeon at Koraq** is slipped through: guards look about with lanterns. The word *Optica* then hides Jason from them.
- **Atalanata's roofs** are crossed in leaps.
- **Serpirca** rides on Jason's shoulders, and he carries Amelia out in his arms.

## Code Changes
- `game/battle/rules.py`: heavy blows. `game/scenes/overworld.py`: `again`, guards. `game/world/tilemap.py`: `unseen`, `caught`, weather that changes. `game/state.py`: companions who are worn.
- `game/engine/capital.py`: Liva, Koraq, Atalanata. `game/engine/deep.py`: ships and the Leviathan's back. `game/engine/enemies.py`: the Leviathan, her tongue, Ziz, the Pirate King.

## Data
`data/story/chapter_20.json` to `chapter_26.json`, twenty-five maps, four enemies, the green sword, and entries in chapters, companions and defeat.

## Art
None needed: placeholders are drawn in code.

## Tasks
- [x] Bosses, guards, carried companions
- [x] Tiles, backdrops, enemies
- [x] Chapters XX to XXVI
- [x] Balance, playthrough test, screenshots
- [x] Reviews

## Verification
- `tests/test_chapters_20_to_26.py` walks the seven chapters, is seen by a guard, and loses to a boss once.
- `tests/test_jump.py` starts every new scene.
- Simulated fights: someone who defends on the warning and heals usually wins; someone who only attacks almost never does.

## Risks
- A boss too hard for a player who never spent their stat points. The white sword guards better, and is the easier way.
