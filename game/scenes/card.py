"""A black title card between scenes: a chapter heading or a passage of time."""
from game import settings
from game.engine import ui
from game.engine.app import Scene

FADE_TIME = 0.5


class Card(Scene):
    def __init__(self, app, lines):
        super().__init__(app)
        self.lines = lines  # the first line is the heading
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        if self.t > FADE_TIME and (self.input.pressed("confirm") or self.t > 4.0):
            self.app.pop()

    def draw(self, surf):
        k = min(1.0, self.t / FADE_TIME)
        y = settings.VIEW_H // 2 - 14 * len(self.lines)
        for i, line in enumerate(self.lines):
            base = settings.COLOR_HILITE if i == 0 else settings.COLOR_TEXT
            color = tuple(round(c * k) for c in base)
            ui.text(surf, line, (settings.VIEW_W // 2, y), color, scale=2 if i == 0 else 1, align="center")
            ui.dot(surf, line, (settings.VIEW_W // 2 - ui.text_width(line, 2 if i == 0 else 1) // 2 - 12, y + 3))
            y += 38 if i == 0 else 22
