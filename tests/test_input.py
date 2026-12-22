"""An Xbox controller drives the game, played through SDL's controller events."""
import pygame

from game.scenes.overworld import Overworld
from game.scenes.pause import PauseMenu
from game.scenes.title import Title


def _button(app, button, down=True):
    kind = pygame.CONTROLLERBUTTONDOWN if down else pygame.CONTROLLERBUTTONUP
    pygame.event.post(pygame.event.Event(kind, button=button, instance_id=0))
    app.step(1 / 60)


def _stick(app, x, y):
    for axis, value in ((pygame.CONTROLLER_AXIS_LEFTX, x), (pygame.CONTROLLER_AXIS_LEFTY, y)):
        pygame.event.post(pygame.event.Event(pygame.CONTROLLERAXISMOTION, axis=axis, value=value, instance_id=0))
    app.step(1 / 60)


def test_the_stick_moves_a_menu_once_per_push(app):
    app.push(Title(app))
    menu = app.scenes[0].menu
    _stick(app, 0, 30000)
    assert menu.index == 1 and app.input.using_pad
    for value in (31000, 14000, 17000):  # wobbling is still the same push
        _stick(app, 0, value)
    assert menu.index == 1
    _stick(app, 0, 0)
    _stick(app, 0, 30000)
    assert menu.index == 0


def test_buttons_start_open_and_close(app):
    app.push(Title(app))
    _button(app, pygame.CONTROLLER_BUTTON_A)
    ow = app.scenes[-1]
    assert isinstance(ow, Overworld)
    ow.script.clear()
    ow.entered, ow.fade = False, 0
    app.scenes = [ow]
    _button(app, pygame.CONTROLLER_BUTTON_START)
    assert isinstance(app.scenes[-1], PauseMenu)
    _button(app, pygame.CONTROLLER_BUTTON_START)
    assert app.scenes == [ow]


def test_holding_and_unplugging(app):
    app.push(Title(app))
    _button(app, pygame.CONTROLLER_BUTTON_DPAD_LEFT)
    _button(app, pygame.CONTROLLER_BUTTON_B)
    assert app.input.held("left") and app.input.held("run")
    _button(app, pygame.CONTROLLER_BUTTON_B, down=False)
    assert not app.input.held("run")
    pygame.event.post(pygame.event.Event(pygame.CONTROLLERDEVICEREMOVED, instance_id=0))
    app.step(1 / 60)
    assert not app.input.held("left")
