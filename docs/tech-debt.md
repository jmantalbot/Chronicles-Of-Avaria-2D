# Tech Debt

Problems noticed while doing something else. One line each: file, what's wrong, why it matters. Fix them in their own PR and delete the line.
- `game/state.py`: the first `rules.BATTLE_PARTY_SIZE` members fight, but outside battle there is no way to choose who; the pause menu needs a "reorder" action that calls `GameState.swap`.
- `game/scenes/pause.py`, `game/state.py`, `game/battle/rules.py`: menu hints and battle messages are Python strings, though AGENTS.md says player-facing text belongs in `data/`.
- **Collin shoots before he has a bow** (`data/party.json`): he fights with arrows from chapter II, but Vithia gives him his bow in chapter IX. Either he brings a hunting bow from home (new lore) or his early moves need to change.
