"""Run pygame without opening a window, so tests work in CI."""
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(autouse=True)
def saves(tmp_path, monkeypatch):
    """Tests save to a folder of their own, never over the player's files."""
    from game import settings
    monkeypatch.setattr(settings, "SAVES", tmp_path / "saves")
    return settings.SAVES


@pytest.fixture
def app():
    yield from _run_app()


@pytest.fixture(scope="module")
def shared_app():
    """One game for a whole file of tests, which keeps the art it has drawn. Each test must start its own state."""
    yield from _run_app()


def _run_app():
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
