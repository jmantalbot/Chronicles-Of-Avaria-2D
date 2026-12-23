"""The full-screen pictures shown at the story's most important moments."""
import pygame
import pytest

from game import data, jump, settings
from game.engine import art
from game.engine.paintings import PAINTINGS
from game.scenes.dialogue import Dialogue
from tests.playing import settle


def pixels(img):
    return pygame.image.tobytes(img, "RGB")


@pytest.mark.parametrize("name", PAINTINGS)
def test_every_painting_fills_the_screen_and_moves(app, name):
    before = pixels(art.picture(name, 0))
    img = art.picture(name, 1.3)
    assert img.get_width() >= settings.VIEW_W and img.get_height() >= settings.VIEW_H
    assert pixels(img) != before


@pytest.mark.parametrize("scene_id", ["inn_amelia", "sea_cave"])
def test_a_scene_shows_its_pictures_and_keeps_them_moving_behind_the_words(app, scene_id):
    jump.start(app, scene_id)
    ow = app.scenes[0]
    asked = [s["picture"] for s in next(s for s in data.story() if s["id"] == scene_id)["do"] if s.get("picture")]
    shown = []
    for _ in range(6000):
        now = ow.pictures.now
        if now and (not shown or shown[-1] != now.name):
            shown.append(now.name)
        if now and isinstance(app.scenes[-1], Dialogue):
            age = now.age
            app.step(0.05)
            assert now.age > age
        app.input._pressed.add("confirm")
        app.step(0.05)
        if shown == asked:
            break
    assert shown == asked
    settle(app, ow)
    assert ow.pictures.now is None


def test_a_png_replaces_a_painting(app, tmp_path, monkeypatch):
    (tmp_path / "pictures").mkdir()
    img = pygame.Surface((680, 380))
    img.fill((10, 200, 30))
    pygame.image.save(img, str(tmp_path / "pictures" / "inn_ink.png"))
    monkeypatch.setattr(settings, "ASSETS", tmp_path)
    art.clear()
    assert art.picture("inn_ink", 0).get_at((300, 100))[:3] == (10, 200, 30)
    art.clear()
