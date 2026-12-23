"""A full-screen picture shown over the map while a story scene plays: {"picture": name, "drift": [right, down]}."""
from game import settings
from game.engine import art

MELT = 0.8    # seconds for one picture to melt into the next
DRIFT = 14.0  # seconds a picture takes to drift across


class Picture:
    def __init__(self, name, drift=(0, 0)):
        self.name, self.drift, self.age = name, drift, 0.0

    def draw(self, surf, strength):
        img = art.picture(self.name, self.age)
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
