# Chapters IX to XIII: Qantan to the Macafir road

## Goal
The story goes on from the golden bridge to the moment Jason first speaks *Ampta*: the city of Qantan, the horses, Vithia's training across Hinshawt, the volcano and the Phoenix, the witch of Fenitas, and the night the Crusada Aicra come.

## Lore
The revised manuscript stops at chapter VIII, so these follow v3, cut to fit a text box: Qantan (XX March), The Hinshawt Wilderness (XXV March), The Hinshawt Volcano (XXXI March), The Last City in Avaria: Fenitas (X April), Danger (XI April). Spelling follows `glossary.md` (Amptavæen, Prætia, Orabutæ).
- v3 numbers them VIII, IX, XII, XIII and XIV; the game counts on from the revision, IX to XIII (open question 13).
- Left out: "You're the guide that the Bishop told me to meet" (the revision removed that prophecy, open question 1). Amelia's account of the pirates stays restrained.
- No new creatures: wolves on the plains, the Aicra on the road.

## Design
- **Eric fights** from Qantan on, with the golden trident. He, Collin, Jason and Vithia make a party of four; Katelyn still travels along.
- **Weapons for all three:** the trident, Collin's new bow, and later Jason's armour from Fenitas (a second slot of gear, saved like the first).
- **Vithia as an opponent.** The first lesson cannot be won. The later ones teach one command at a time, as Daniel's did.
- **Danger** is a battle that can be won or lost. The story goes on either way, because the Aicra don't stay down.
- **Ampta.** The word fails in the scene three times. Then Jason learns it, alone against the last demon, and the player speaks it.
- **Horses** have their own coats: Darwinia black, Maxia white, Rialto and Dina brown.

## Code Changes
- `game/scenes/battle.py`: a story battle that can go either way (`battle`), `who` fights it, no fleeing from the story.
- `game/state.py`: gear in two slots, `learn` and `armour` steps. `game/scenes/overworld.py`: coats by rider, rain, `shake`.
- `game/scenes/pause.py`: four members fit on the party page; pictures of a trident and a bow.
- `game/engine/`: `city.py` (cobbles, stone houses, market), `plains.py` (grass, streams, the volcano), Vithia as an enemy, the trident, new backdrops.

## Data
`data/story/chapter_9.json` to `chapter_13.json`, seventeen maps, `data/armour.json`, `data/horses.json`, and entries in party, skills, weapons, enemies, chapters, defeat and music.

## Art
None needed: placeholders are drawn in code.

## Tasks
- [x] Battle steps, gear, Eric, the party page
- [x] Tiles, sprites, backdrops, a tune for Fenitas
- [x] Chapters IX and X
- [x] Chapters XI, XII and XIII
- [x] Playthrough test, screenshots, balance, reviews

## Verification
- `tests/test_chapters_9_to_13.py` walks the five chapters on foot. It also checks that a lost story battle leaves the party rested, that `who` keeps the others out, and that armour is saved.
- `tests/test_jump.py` starts every new scene.
- By hand: `python main.py --dev`, start at Chapter IX, play to the Macafir road.

## Risks
- Saves made before this have no armour slot: they must still load.
- Eric changes the balance: four fighters against groups tuned for three.
