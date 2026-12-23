"""A full-screen picture shown over the map while a story scene plays: {"picture": name, "drift": [right, down]}."""
import math

import pygame

from game import data, settings
from game.engine import art

MELT = 0.8    # seconds for one picture to melt into the next
DRIFT = 14.0  # seconds a picture takes to drift across


def fire(img, t):
    """Firelight never holds still. It only darkens, so what is black stays black."""
    k = 234 + round(9 * math.sin(t * 7.3) + 7 * math.sin(t * 17.1 + 1) + 5 * math.sin(t * 2.1))
    img.fill((k, k - 4, k - 8), special_flags=pygame.BLEND_RGB_MULT)


def northern_lights(img, t):
    """Curtains of light, brightening and dying as they cross."""
    for x in range(0, img.get_width(), 4):
        k = 205 + round(50 * math.sin(x / 74 + t * 0.55) * math.sin(x / 31 - t * 0.38))
        img.fill((k, k, k), (x, 0, 4, img.get_height()), special_flags=pygame.BLEND_RGB_MULT)


# How the light moves in each picture, as data/pictures.json names it.
LIGHTS = {"fire": fire, "northern_lights": northern_lights}


class Picture:
    def __init__(self, name, drift=(0, 0)):
        self.name, self.drift, self.age = name, drift, 0.0
        self.light = LIGHTS.get(data.load("pictures")[name])

    def draw(self, surf, strength):
        img = art.picture(self.name)
        if self.light:
            img = img.copy()
            self.light(img, self.age)
        along = min(1.0, self.age / DRIFT)
        along = along * along * (3 - 2 * along) - 0.5  # it sets off and settles gently
        room = img.get_width() - settings.VIEW_W, img.get_height() - settings.VIEW_H
        at = [-round(min(r, max(0, r / 2 + d * along))) for r, d in zip(room, self.drift, strict=True)]
        img.set_alpha(round(255 * strength))
        surf.blit(img, at)


class Pictures:
    """The picture on screen, and the one it is melting out of. Either may be None: the map."""

    def __init__(self):
        self.now = self.last = None
        self.melting = 0.0

    def show(self, name, drift=(0, 0)):
        self.last, self.now = self.now, name and Picture(name, drift)
        self.melting = MELT

    def update(self, dt):
        self.melting = max(0.0, self.melting - dt)
        for p in filter(None, (self.last, self.now)):
            p.age += dt

    def draw(self, surf):
        gone = self.melting / MELT
        if self.last and gone:
            self.last.draw(surf, 1 if self.now else gone)
        if self.now:
            self.now.draw(surf, 1 - gone)
