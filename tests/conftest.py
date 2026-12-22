"""Run pygame without opening a window, so tests work in CI."""
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def app():
    from game.engine.app import App
    a = App()
    yield a
    import pygame

    from game.engine import art, music, ui
    pygame.quit()
    # Fonts and images belong to the pygame session that made them.
    ui._boxes.clear()
    art.clear()
    music.reset()
