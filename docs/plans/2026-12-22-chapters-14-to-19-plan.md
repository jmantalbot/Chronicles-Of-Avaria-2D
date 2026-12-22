# Chapters XIV to XIX: the Lingua Eldera to the road to Liva

## Goal
The story goes on from the night Jason first spoke *Ampta* to the day he learns he is Emperor, and past it: learning the Lingua Eldera, the first flight, the cave of the Eight Paths, the Altarian city of Macafir, and the second trial.

## Lore
From v3, cut to fit a text box: The Lingua Eldera (XII April), The Cave on the Cliffs of Mantaria (XIX April), The Towering City of Macafir (XXVI April), The Burden of Destiny (XXVII April), The Cave Part II (X May), The Meaning of Life (XXV May). Spelling follows `glossary.md`.
- v3 numbers them XV to XX; the game counts on, XIV to XIX (open question 13).
- The arch names and inscriptions are quoted as written. *Vaianta da Paladinia*, *Altarena da Papatia* and *Mayadonna* follow the glossary (questions 6 and 16).
- The Altaria are about a foot tall and their king six and a half feet, as in the book (question 25).

## Design
- **Flight.** A map can be `"flying"`: the leader is in the air, faster, over sea and rock. The player flies along the cliff until they find the cave.
- **The trial of faith** is played, not watched. *Do not move.* The words come at their own pace, and pressing any direction starts the trial again.
- **Looking at things** can start a scene (`look`), so the player chooses the arch, reads the doors and picks up the cups.
- **The cups** each hold a memory, played on the old maps. The plain wooden bowl comes last.
- **The Shield of Faith** goes in a third slot of gear.
- **Ircta** joins Jason's words in chapter XIV, with the flood it causes.

## Code Changes
- `game/scenes/overworld.py`: `look` trigger; steps `trial`, `hear`, `plain`; flying maps.
- `game/state.py`: a shield slot. `game/world/actor.py`: how someone flying is drawn.
- `game/engine/heights.py`: cliffs, open sea, the cave's doors and arches, the great tree. The Altaria in `sprites.py`.

## Data
`data/story/chapter_14.json` to `chapter_19.json`, thirteen maps, and entries in chapters, armour, enemies and defeat.

## Art
None needed: placeholders are drawn in code.

## Tasks
- [x] Trial, look, flight, the shield slot
- [x] Tiles and the Altaria
- [x] Chapters XIV to XVI
- [x] Chapters XVII to XIX
- [x] Playthrough test, screenshots, balance, reviews

## Verification
- `tests/test_chapters_14_to_19.py` walks (and flies) the six chapters, and checks that moving in the trial starts it over.
- `tests/test_jump.py` starts every new scene.

## Risks
- Text that moves on by itself must stay long enough to read.
- Saves from before the shield slot must still load.
