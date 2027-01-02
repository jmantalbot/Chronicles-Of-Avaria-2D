"""A text box at the bottom of the screen that types out lines one at a time."""
from game import settings
from game.engine import ui
from game.engine.app import Scene

CHARS_PER_SEC = 50
LINES_PER_BOX = 3


class Dialogue(Scene):
    transparent = True

    def __init__(self, app, lines, speaker=None, on_close=None):
        super().__init__(app)
        self.speaker = speaker
        self.on_close = on_close
        self.rect = (10, settings.VIEW_H - 96, settings.VIEW_W - 20, 86)
        # Each page is up to three wrapped lines.
        self.pages = []
        self.sources = []  # the whole line each page is part of
        for line in lines:
            wrapped = ui.wrap(line, self.rect[2] - 44)
            for i in range(0, len(wrapped), LINES_PER_BOX):
                self.pages.append(wrapped[i:i + LINES_PER_BOX])
                self.sources.append(line)
        self.index = 0
        self.shown = 0.0
        self.t = 0.0

    def _full_len(self):
        return sum(len(line) for line in self.pages[self.index])

    def update(self, dt):
        self.t += dt
        self.shown += CHARS_PER_SEC * dt
        if self.input.pressed("confirm") or self.input.pressed("cancel"):
            if self.shown < self._full_len():
                self.shown = self._full_len()  # first press finishes the page
            else:
                self.index += 1
                self.shown = 0
                if self.index >= len(self.pages):
                    self.app.pop()
                    if self.on_close:
                        self.on_close()

    def draw(self, surf):
        if self.index >= len(self.pages):
            return
        r = ui.box(surf, self.rect)
        if self.speaker:
            tag = ui.box(surf, (r.x + 8, r.y - 26, ui.text_width(self.speaker) + 28, 30))
            ui.text(surf, self.speaker, (tag.x + 14, tag.y + 8), settings.COLOR_HILITE)
        ui.mark(surf, self.sources[self.index], (r.right - 8, r.y - 12), align="right")
        remaining = int(self.shown)
        y = r.y + 14
        for line in self.pages[self.index]:
            ui.text(surf, line[:max(0, remaining)], (r.x + 18, y))
            remaining -= len(line)
            y += ui.LINE_H + 2
        if self.shown >= self._full_len():
            # A small bouncing "more" arrow, pointing down.
            bob = int(self.t * 4) % 2
            x, yy = r.right - 22, r.bottom - 16 + bob
            for i in range(5):
                surf.fill((20, 18, 34), (x - 1 + i, yy + i - 1, 9 - 2 * i, 1))
                surf.fill((250, 250, 252), (x + i, yy + i, 7 - 2 * i, 1))
