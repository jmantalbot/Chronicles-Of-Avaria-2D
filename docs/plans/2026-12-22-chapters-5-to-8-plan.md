# Chapters V to VIII, saving, and starting anywhere

## Goal
The story goes on past the snowy plains: the send-off, the mountain path, the storm, the cave where Eric and Katelyn catch up, the prayer on the pass, the angel's visions, the switchbacks, and the Sofia Pont, where Vithia joins. The player can save in three slots and come back later. Whoever is testing can start at any scene of any chapter.

## Lore
Dialogue follows the revised manuscript, chapters V (XI March), VI (XIII March), VII (XV March) and VIII (XIX March), cut to fit a text box. Spelling follows `glossary.md` (Evangelion, Sofia Pont, Cervidæ). No new names, places or creatures.
- The game already lets the brothers fight, so Vithia's "Do any of you fight?" "No, sir." is left out.
- Eric and Katelyn travel with the party but do not fight: neither is a fighter in these chapters.

## Design
- **Saving.** Pause menu, Save: three slots, with a question before one is written over. The title screen offers Continue once a save exists. A file holds the whole `GameState`. Looks, names and weapon bonuses are not saved but read from `data/`, so later art and balance changes reach old saves. A damaged file shows as unreadable and can be written over.
- **Starting anywhere.** `main.py --dev` adds Chapters to the title and pause menus: pick a chapter, then a scene. The game applies what every earlier scene would have changed, raises the party to the chapter's level, and starts the scene.
- **Companions.** A story step sets who walks behind the party without fighting.
- **Newcomers** join at the leader's level, or Vithia would arrive at level 1.
- **Maps that change** when a flag is set: the mountain path falls away under the brothers.
- **Weather**: a map can ask for a storm, or none.

## Code Changes
- `game/state.py`: `apply` (the story steps that only change state), `to_dict`/`from_dict`, companions, newcomers' level.
- `game/save.py`: slots on disk. `game/jump.py`: the state just before any scene.
- `game/scenes/slots.py`, `game/scenes/chapters.py`: the two menus. `title.py`, `pause.py`, `main.py`: ways in.
- `game/scenes/overworld.py`, `game/world/tilemap.py`: companions, map changes, weather, campfire light.
- `game/engine/tiles.py`, `props.py`, `sprites.py`: chasm, golden bridge, ash, ruins; tent, campfire, boulder, fountain; the angel.

## Data
`data/story/chapter_5.json` to `chapter_8.json`, `data/chapters.json`, `data/companions.json`, new maps, `data/defeat.json`.

## Art
None needed: placeholders are drawn in code.

## Tasks
- [x] Save files and the Save menu
- [x] Start at any chapter
- [x] Companions, weather, changing maps, new art
- [x] Chapters V and VI
- [x] Chapters VII and VIII
- [x] Playthrough test, screenshots, balance, reviews

## Verification
- `tests/test_save.py`: a state survives a save; a damaged file does not crash the menu; the menus work by key press.
- `tests/test_jump.py`: every scene in the story can be started and played to its end.
- `tests/test_chapters_5_to_8.py`: the four chapters play in order by walking and talking.
- By hand: `python main.py --dev`, start at Chapter V, play to the bridge, save, quit, continue.

## Risks
- A jump can drift from real play if a scene's effects live outside `GameState.apply`; the test for every scene guards that.
