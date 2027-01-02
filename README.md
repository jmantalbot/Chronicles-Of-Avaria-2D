# Chronicles of Avaria (2D)

A 2D top-down pixel-art RPG with turn-based battles, set in the world of
*The Avarian Chronicles*. The lore lives in `C:\dev\Chronicles-of-Avaria\docs\lore\`.

Built with Python and [pygame-ce](https://pyga.me/).

## Run it

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

For development (tests and lint), install `requirements-dev.txt` instead:

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check .
```

**Controls:** arrows/WASD move, Shift runs, Z/Enter/Space confirm or talk,
X/Backspace go back, Esc/Tab open the menu, F11 toggles fullscreen.

**Xbox controller:** left stick or D-pad moves, hold B or X to run, A confirms or talks,
B goes back, Start opens the menu. Plug it in before or during play.

## Saving

Open the menu and choose **Save**: there are three slots, kept as files in `saves/`. The title screen
offers **Continue** once there is one.

## Start anywhere, for testing

```powershell
.venv\Scripts\python main.py --dev
```

This adds **Chapters** to the title and pause menus. Pick a chapter, then a scene: the game sets up the party,
levels, swords, bag and story as they would be by then, and plays that scene. A new chapter file needs a line in
`data/chapters.json` with its name and the level the party should be.

The pause menu also gets **Volumes**. The story stops at the end of Volume I, but the people who travel beside Jason in
Volumes II to V can already fight: Sierra, Sofia, Amptavæen, Behemoth, Aguardia, Devin, Calypso and the Menistra. Pick a volume
and its party joins you where you stand, at the level that volume should begin at (`data/volumes.json`). Try it on a
save you don't mind changing.

## What's in the demo

- **Sealenski:** Jason's home, the church, the Danska forge, the inn and the pier.
  Talk to Sierra to rest (she restores HP and MP), and to Daniel, Bishop
  Alakhine and Amelia.
- **The Snowy Plains:** leave by the road east. Deep snow drifts work like tall grass:
  pirates, and the odd Crusada Aicra, attack while you walk through them.
- **The mountains and the Sofia Pont:** the road east goes on through Chapters V to VIII, over the mountain path,
  through the storm and up the switchbacks to the golden bridge, where Vithia joins.
- **Hinshawt:** Chapters IX to XIII. Weapons and horses in Qantan, Vithia's lessons on the plains, the volcano,
  the market at Fenitas, and the night road where Jason first speaks *Ampta*. Eric fights from Qantan on.
  Tall grass hides wolves.
- **The Cliffs of Mantaria and Macafir:** Chapters XIV to XIX. *Ircta* and its flood, flying off the cliffs, the cave
  of the Eight Paths and its two trials (stand still when the Voice tells you to), and the owls' city in the great
  cedar, where their king gives Jason a shield. The demo ends on the road to Liva.
- **Skills:** every foe has weak points to find. Hit one with a skill and it goes down, and
  you act again; put them all down and everyone rushes in. Bonds are moves for two. Only
  pressing Fight will lose. See `docs/decisions/0005-battle-skills.md`.
- **Who fights:** everyone who travels with you can. When there are more than four, choose
  who fights under Line-Up in the menu (Jason always does); the rest wait, and can be
  swapped in. The four you bring decide which weak points you can reach.
- **Battles:** everyone takes turns by speed. Fight, Defend, Skills, Eldera (spells),
  Bond, Item, Swap, Flee. Skills cost **MP** and need enough of it.
  Speaking the Lingua Eldera costs **MP**. When MP runs out, the word draws
  on the speaker's body instead (2 HP per missing point), and it can knock him out:
  "to every act of magic, there is a cost". The Aicra are weak to *Ampta* (fire).
  Winning gives XP and Italos. Foes the party has outgrown teach very little. Each level gives a point to spend on a stat, from the
  menu under Party. Losing wakes you at home with half your Italos.

## Where things are

| Path | What it is |
| --- | --- |
| `main.py` | Starts the game |
| `game/settings.py` | Screen size (640x360, scaled up), tile size (32), speeds, colours |
| `game/engine/` | Main loop and scene stack, input, menus and text, image loading |
| `game/world/` | Tile maps and grid movement |
| `game/scenes/` | Title, overworld, dialogue, pause menu, battle |
| `game/battle/rules.py` | Damage, spells, items: tune the numbers here |
| `game/state.py` | The party, stats, levelling, the bag (what a save file will hold) |
| `data/*.json` | Party, enemies, Eldera words, items, starting state |
| `data/maps/*.json` | Maps as rows of characters, plus NPCs, signs and exits |
| `assets/tiles/`, `assets/sprites/` | Your pixel art |
| `tests/` | pytest suite, including a headless playthrough |
| `docs/` | Decisions, plans, solved problems, tech debt |
| `util/newWindow_Win11.py` | The earlier raw Win32 window experiment (not used by the game) |

## How changes land

Every change goes through a pull request; nothing is committed straight to `main`.
With Claude Code the path is `/plan` → `/implement` → `/validate` → `/review` →
`/create-pr`. GitHub Actions runs lint and tests on every PR. The rules for agents
(and people) are in [AGENTS.md](AGENTS.md).

## Changing the music

Tunes are written in `data/music.json` and rendered with
`.venv\Scripts\python tools/compose.py`. To use your own recording, save it as
`assets/music/<name>.ogg`. How to write one: `docs/decisions/0003-music-as-data.md`.

## Adding your art

Anything without a PNG is drawn by code as a placeholder (`game/engine/art.py`).
Save a PNG with the right name and it's picked up automatically:

- **Tiles**, 32x32: `assets/tiles/<name>.png`. Names: `snow`, `ice` (yours already),
  `drift`, `path`, `water`, `pine`, `rock`, `wall`, `chapel`, `roof`, `door`,
  `chapel_door`, `pier`.
- **Characters**, a 96x192 sheet: `assets/sprites/<name>.png` with 4 rows
  (down, left, right, up) of 3 frames (stand, step, other step), each 32x48, feet
  on the bottom row. `<name>` is the look's `sprite` in `data/`. The eight main
  characters have one; everyone else is drawn by code. Three more columns
  (192x192) show someone searching a bag, facing down. `"sheet": "<name>"` in a
  look (or in armour's look) shows another sheet, like `katelyn_bride`.
- **A sword at the hip**: `assets/sprites/hip_<sword>.png`, a sheet laid over the
  wearer's own.
- **Enemies**: `assets/enemies/<name>.png`, any size: five poses side by side
  (idle, breathe, windup, strike, hurt), facing right, feet on the bottom row.
  `<name>` is the enemy's `sprite` in `data/enemies.json`. The ones there now are
  drawn by `tools/draw_enemies.py`, which overwrites them when it runs.
- **The party in battle**: `assets/battlers/<name>.png`, seen from behind, with
  the ten poses in `BATTLER_POSES` (`game/engine/art.py`) side by side. What they
  hold is a sheet of the same size laid over it: `jason_white.png`, `shield.png`.
  Drawn by `tools/draw_party.py`.

In Pixil, export at 1x with a transparent background.

## Making a map

Copy `data/maps/snowy_plains.json`. Each character in `rows` is one tile, as
named in `legend`; every row must be the same length. `warps` connect maps,
`signs` make a tile say something when you face it and press Z, and
`encounters` sets the battle rate and enemy groups for `drift` tiles.

For a room, copy `data/maps/home.json`: two rows of wall along the top, `void`
around it and a `mat` in the doorway. Furniture that covers several tiles is one
picture, so repeat its character. `"indoors": true` stops the snow, and
`"light": {"ambient": [r, g, b]}` darkens the map except near fires, candles and
windows (add `if`/`unless` flags to make a map dark only for part of the story).

## Replacing the placeholder text

Press **F2** while playing to see whose words each line is, and where to find it. It starts switched on with `--dev`.

| Mark | Meaning |
| --- | --- |
| Red, **Placeholder** | Written by an agent. Yours to replace |
| Gold, **Adapted** | Based on a line of the novel, but shortened or reworded |
| Green, **Yours** | Word for word from the novel, or rewritten by you |

The mark gives the file and line, such as `chapter_10.json:58`. Story files are in `data/story/`, and maps in
`data/maps/`. Change the words between the quotation marks, save, and start the game again: the line turns green by
itself. To keep a placeholder as it is, delete it from `data/placeholders.json`.

To list everything still to be written:

```powershell
.venv\Scripts\python -m game.words
```
