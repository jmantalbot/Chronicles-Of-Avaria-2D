---
title: pygame fonts and images break after pygame.quit()
area: tests
symptoms: ["pygame.error: Invalid font (font module quit since font created)"]
---

## Symptom
The second test that starts the game fails with `pygame.error: Invalid font (font module quit since font created)`.

## Root cause
`game/engine/ui.py` caches fonts and `game/engine/art.py` caches images at module level. Those objects belong to the pygame session that created them, and `pygame.quit()` invalidates them, but the module caches outlive it.

## Fix
The `app` fixture in `tests/conftest.py` clears `ui._fonts` and `art._cache` after `pygame.quit()`.

## How to prevent it
Any new module-level cache of pygame objects must be cleared in the same fixture.
