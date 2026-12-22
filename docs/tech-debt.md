# Tech Debt

Problems noticed while doing something else. One line each: file, what's wrong, why it matters. Fix them in their own PR and delete the line.
- `game/scenes/pause.py`: the party page gives each member 100 px, so only three fit; a party of four or more runs off the panel (needs a scrolling list or a compact row per member).
- `game/state.py`: the first `rules.BATTLE_PARTY_SIZE` members fight, but outside battle there is no way to choose who; the pause menu needs a "reorder" action that calls `GameState.swap`.
- `game/scenes/pause.py`, `game/state.py`, `game/battle/rules.py`: menu hints and battle messages are Python strings, though AGENTS.md says player-facing text belongs in `data/`.
