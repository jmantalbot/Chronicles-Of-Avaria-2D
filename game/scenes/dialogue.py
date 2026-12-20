"""A text box at the bottom of the screen that types out lines one at a time."""
from game import settings
from game.engine import ui
from game.engine.app import Scene

CHARS_PER_SEC = 60


class Dialogue(Scene):
    transparent = True

    def __init__(self, app, lines, speaker=None, on_close=None):
        super().__init__(app)
        self.lines = list(lines)
        self.speaker = speaker
        self.on_close = on_close
        self.index = 0
        self.shown = 0.0
        self.rect = (8, settings.VIEW_H - 88, settings.VIEW_W - 16, 80)
        self.wrapped = [ui.wrap(line, self.rect[2] - 28) for line in self.lines]

    def _full_len(self):
        return sum(len(line) for line in self.wrapped[self.index])

    def update(self, dt):
        self.shown += CHARS_PER_SEC * dt
        if self.input.pressed("confirm") or self.input.pressed("cancel"):
            if self.shown < self._full_len():
                self.shown = self._full_len()  # first press finishes the line
            else:
                self.index += 1
                self.shown = 0
                if self.index >= len(self.lines):
                    self.app.pop()
                    if self.on_close:
                        self.on_close()

    def draw(self, surf):
        if self.index >= len(self.lines):
            return
        r = ui.box(surf, self.rect)
        y = r.y + 10
        if self.speaker:
            ui.text(surf, self.speaker, (r.x + 14, y), settings.COLOR_HILITE)
            y += 20
        remaining = int(self.shown)
        for line in self.wrapped[self.index]:
            ui.text(surf, line[:remaining], (r.x + 14, y))
            remaining -= len(line)
            if remaining <= 0:
                break
            y += 18
        if self.shown >= self._full_len():
            ui.cursor(surf, r.right - 18, r.bottom - 16)
