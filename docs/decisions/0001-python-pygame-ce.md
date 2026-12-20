# 0001: Python and pygame-ce

**Date:** 2026-12-19. **Status:** accepted.

## Context
The folder began as a Metroidvania, with a hand-rolled Win32/OpenGL window in Python (`util/`). The game is now a 2D top-down RPG with turn-based battles, in the style of Pokemon Emerald and Chrono Trigger: tile maps, grid movement, menus and text boxes.

## Decision
Write it in Python with pygame-ce. The game draws to a 640x360 surface that pygame scales up with crisp pixels. Content is JSON in `data/`, and maps are text grids.

## Why
- The existing code and the user's habits are Python.
- The genre needs no physics or 3D; a small loop with a scene stack covers it.
- Everything an agent needs to read (code, data, maps) is text, so it can be reviewed and tested headlessly.
- pygame-ce is the maintained fork of pygame, with `SCALED` rendering and `scale_by`.

## Alternatives
- **Godot:** a visual tile-map editor and export to many platforms, but scenes are partly editor-driven and harder for agents to review. Worth revisiting if map editing by hand becomes the bottleneck.
- **Raw Win32/OpenGL** (the `util/` experiment): too much engine work before any game.

## Consequences
- Maps are edited as text for now; Tiled (`.tmx`) support is a later option.
- Shipping means bundling Python (e.g. PyInstaller).
