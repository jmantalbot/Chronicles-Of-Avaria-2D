# Visual Overhaul

## Goal
The game looks like a polished 16-bit/GBA-era RPG (the bar: Pokemon Emerald, Final Fantasy IV-VI, Chrono Trigger), or better: crisp pixel text in framed windows, a snowy Sealenski that reads as one painted scene, charming outlined characters, striking enemies and painted battle backdrops.

## Lore
Sealenski in March MDVIII: a snowy fishing hamlet on a fjord, with the Notre Luminas (northern lights) in the north. Character looks follow `docs/lore/characters.md` and the design brief `docs/design/characters/amelia-and-jason.md` in the 3D project (Jason ash blond with a sheepskin-lined coat and the white sword; Amelia the only redhead, green kirtle, grey-blue cloak, light blue ribbon). The Crusada Aicra wear cloaks and carry scythes.

## Design
- **Resolution stays 640x360 with 32x32 tiles** (the user's choice; 64x64 is a later option). Characters are 32x48, enemies up to ~96 px.
- **Pixel font** from `assets/fonts/avaria_font.txt`, drawn at 2x.
- **Windows:** banded, dithered blue gradient in a bevelled white frame.
- **Tiles** know their neighbours (road edges, shore foam, roof ridges and eaves, corners, shadows); pines are two tiles tall via a front layer drawn over characters; the sea animates over 4 frames.
- **Overworld:** soft shadows under characters, three-frame walk, falling snow in three depths.
- **Battle:** message window on top, enemy names and party status below, a pop-up command window, white hit flash, red fade-out for the defeated, bouncing damage numbers.
- **Art is chosen competitively:** two subagent artists per area (tiles, characters, enemies, backdrops) with different approaches, judged on screenshots from `tools/screenshots.py`.

## Code Changes
- `game/engine/font.py`, `pixel.py`: the font and pixel-art helpers.
- `game/engine/tiles.py`, `sprites.py`, `enemies.py`, `backdrops.py`: the art, behind `art.py`, which prefers a PNG when one exists.
- `game/world/tilemap.py`, `actor.py`, `game/scenes/*`: rendering and layout.
- `tools/screenshots.py`: renders every key screen and contact sheets.

## Data
Character `look` fields may grow (outfits, hair styles) to suit the winning sprites. Maps may gain `battle_bg`.

## Art
None needed from the user: everything is drawn in code. The draft Pixil tiles move to `assets/tiles/drafts/`; a PNG dropped into `assets/tiles/` still replaces a tile.

## Tasks
- [x] Pixel font, windows, cursor, bars
- [x] Neighbour-aware tiles, front layer, animated sea, snowfall
- [x] 32x48 characters and battle restyle
- [x] Screenshot tool
- [x] Competing art entries; pick the best per area
- [x] Integrate winners, update looks in data
- [ ] Validate: lint, tests, screenshots

## Verification
- `pytest`: existing suite, including the headless playthrough, must pass with the new art.
- Screenshots of every key screen reviewed before the PR.
- Playtest: walk Sealenski and the plains, talk to everyone, fight each enemy type; check that walking behind a pine hides the character's lower half, the sea moves, and text is crisp at 1080p (F11).

## Risks
- Map load time (every tile drawn 4 times for the sea): keep tile drawing fast and cached.
- Procedural art can look noisy: the screenshots are the judge.
