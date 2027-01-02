# AGENTS.md

**Chronicles of Avaria (2D)** is a top-down pixel-art RPG with turn-based battles, in the spirit of Pokemon Emerald and Chrono Trigger, set in the world of *The Avarian Chronicles*. It's written in **Python** with **pygame-ce**.

This file is the single source of truth for every AI agent. `CLAUDE.md` only imports it.

## Stack

- **Python 3.12+** and **pygame-ce** (see `docs/decisions/0001-python-pygame-ce.md`)
- **pytest** for tests (headless: SDL's dummy video driver), **ruff** for lint
- **JSON** in `data/` for all game content: party, enemies, Eldera words, items, maps
- **Pixel art** as PNGs in `assets/`, drawn by the user in Pixil (32x32 tiles)
- **Git** on GitHub (`jmantalbot/MetroidVania`), with GitHub Actions running lint and tests on every PR

Set up: `python -m venv .venv`, then `.venv\Scripts\python -m pip install -r requirements-dev.txt`.

## The Core Rule: Content Is Data

- **Rules live in code** (`game/`). Battle math is in `game/battle/rules.py`.
- **Numbers, names and words live in `data/`.** A new enemy, spell, item, NPC line or map is a JSON edit, not a code change. Never hard-code a stat or a line of dialogue in Python.
- **Art lives in `assets/`.** Code draws a placeholder only until the PNG exists (`game/engine/art.py`).

## Agent Discipline

- **Verify before claiming done.** Run the tests and the game headlessly; don't reason from code alone that it works. Use `/validate`.
- **Don't generate unnecessary code.** No speculative abstractions, no wrappers around things that already work. Three similar lines beat a premature helper.
- **Two strikes.** If a fix fails twice, stop. Re-read the code top-down, say where your mental model was wrong, then continue.
- **When corrected, investigate the user's hypothesis** instead of defending your first diagnosis.
- **Canon is sacred.** The lore lives in the 3D project: `C:\dev\Chronicles-of-Avaria\docs\lore\` (start with `README.md` and `glossary.md`). Never invent names, places, history or characters that contradict it. Spelling follows `glossary.md`. Run the `lore-keeper` agent on any change to player-facing text in `data/`.
- **The author writes the words.** All text in the finished game will be the user's own. Any line an agent writes is a placeholder: add it, exactly as it stands in `data/`, to `placeholder` in `data/placeholders.json` (`adapted` if it reworks a line of the novel). Never replace a line that isn't on that list without asking.
- **One-word mode.** When the user says "yes", "do it" or "push", execute. Don't re-explain the plan.
- **Out-of-scope problems** you notice go in `docs/tech-debt.md` (one line, with file and why), not fixed inline.
- **After fixing a non-obvious bug**, run `/compound` to record it in `docs/solutions/`.

## Repository Shape

| Path | What lives there |
| --- | --- |
| `main.py` | Starts the game |
| `game/engine/` | Main loop and scene stack, input, UI drawing, image loading and placeholders |
| `game/world/` | Tile maps and grid movement |
| `game/scenes/` | Title, overworld, dialogue, pause menu, battle |
| `game/battle/` | Combat rules |
| `game/state.py` | Party, stats, levelling, the bag: everything a save file will hold |
| `data/` | JSON content; `data/maps/` holds the maps |
| `assets/` | Tiles, sprites, fonts |
| `tests/` | pytest suite, including a headless playthrough (`test_smoke.py`) |
| `docs/decisions/` | Architecture decision records (ADRs), numbered |
| `docs/plans/` | Plans written by `/plan` (`YYYY-MM-DD-<topic>-plan.md`) |
| `docs/screenshots/` | Screenshots shown in pull requests, one folder per PR |
| `docs/solutions/` | Solved problems recorded by `/compound` |
| `util/` | The old Win32 window experiment; not part of the game |
| `.claude/` | Agent skills, reviewer agents, hooks and settings |

## Code Placement

1. **A new screen or mode** (shop, save menu, cutscene)? → a `Scene` in `game/scenes/`.
2. **A number someone will tune**? → `data/`, read through `game/data.py`. Not a Python literal.
3. **A line of dialogue, a name or a description**? → `data/`. Never a Python string.
4. **A combat rule**? → `game/battle/rules.py`, with a test in `tests/test_rules.py`.
5. **A decision that constrains future work** (a dependency, a file format, an architecture)? → a new ADR in `docs/decisions/`.

## Branches, Commits and Pull Requests

**Nothing goes straight to `main`.** Every change lands through a pull request.

- **Branch first:** `feature/<kebab-topic>` for features, `fix/<kebab-topic>` for bugs. The `git-gate` hook blocks commits on `main` and pushes to `main`.
- **Commits** are imperative and specific: `Add a shop to the Sealenski inn`, not `stuff`. The hook runs ruff and pytest before each commit and blocks it if either fails.
- **PRs** are opened with `/create-pr`. Every PR says what changed, why, and how it was verified (tests run). Keep PRs small and single-purpose.
- **Screenshots go in the PR.** Any PR that changes what the player sees shows the relevant screenshots, as images, in its **Verification** section. Commit them to `docs/screenshots/<topic>/` (a handful per PR, each with a caption); `/create-pr` says how to embed them. A PR with nothing to see says so.
- **CI** (`.github/workflows/checks.yml`) runs lint and tests on every PR. Don't merge on red.
- **Merging is the user's call.** Agents never merge a PR or enable auto-merge unless the user asks.

## Task Routing

- **Planning a feature** → `/plan`, then `/implement`, `/validate`, `/review`, `/create-pr`
- **Writing dialogue, names or item text** → the lore docs above, then the `lore-keeper` agent
- **Adding art** → `README.md`, "Adding your art"
- **Making a map** → `README.md`, "Making a map"
- **Why Python and pygame-ce** → `docs/decisions/`
