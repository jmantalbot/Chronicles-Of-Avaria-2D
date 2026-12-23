"""The full-screen pictures shown at the story's most important moments."""
import pygame
import pytest

from game import data, jump, settings
from game.engine import art
from game.scenes.dialogue import Dialogue
from game.scenes.picture import LIGHTS, Picture
from tests.playing import settle


def shown(picture, age):
    page = pygame.Surface((settings.VIEW_W, settings.VIEW_H))
    picture.age = age
    picture.draw(page, 1)
    return pygame.image.tobytes(page, "RGB")


@pytest.mark.parametrize("name", data.load("pictures"))
def test_every_picture_fills_the_screen_and_its_light_moves(app, name):
    img, light = art.picture(name), data.load("pictures")[name]
    assert img.get_width() >= settings.VIEW_W and img.get_height() >= settings.VIEW_H
    assert light is None or light in LIGHTS
    picture = Picture(name)
    assert (shown(picture, 0) == shown(picture, 1.3)) == (light is None)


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

