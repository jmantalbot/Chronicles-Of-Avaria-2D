# 0004: Save files

**Date:** 2026-12-22. **Status:** accepted.

## Context
Players need to stop and come back later. Saves must survive changes to the game's numbers and art while it is still being made.

## Decision
- Three slots, each a JSON file in `saves/` beside the game (not in git), written by `game/save.py` from `GameState.to_dict`.
- The player saves from the pause menu, which only opens when no scene is playing. A half-played scene is never saved.
- A file keeps ids, levels, base stats, HP, MP, flags, the bag and the place. It does not keep names, looks, or what a weapon adds: those are read from `data/` on loading.
- A file that can't be read is shown as such and can be written over. It never stops the game.

## Why
- JSON needs no dependency, and a save can be read or fixed by hand while testing.
- Reading looks and weapon bonuses from `data/` means new art and rebalanced swords reach old saves.

## Consequences
- A new field in `GameState` must be added to `to_dict` and `from_dict`; `tests/test_save.py` compares every field and fails if one is forgotten.
- Renaming a map, member, weapon, companion or flag in `data/` breaks the saves that mention it. Before the game is released that is acceptable; afterwards it needs a migration.
- Saves stay beside the game. If it is ever installed somewhere it can't write, `settings.SAVES` must move.
