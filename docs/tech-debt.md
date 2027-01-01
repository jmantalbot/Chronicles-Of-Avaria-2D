# Tech Debt

Problems noticed while doing something else. One line each: file, what's wrong, why it matters. Fix them in their own PR and delete the line.
- `game/scenes/pause.py`, `game/state.py`, `game/battle/rules.py`: menu hints and battle messages are Python strings, though AGENTS.md says player-facing text belongs in `data/`.
- **Amelia has no battle to fight yet** (`data/story/chapter_25.json`): she is in the party, with skills and art, only inside Atalanata, where nobody fights. Volume II is where she will.
- **The fighters of Volumes II to V have no story or enemies yet** (`data/volumes.json`): they can only be tried through Volumes in the `--dev` pause menu, and their numbers are a first guess until those volumes have battles to balance against. Aguardia speaking Eldera, and the looks of Sofia, Aguardia, Devin and Calypso, are proposals the books don't settle.
