"""Text, windows, bars and menus shared by every scene.

Windows follow the classic 16-bit RPG look: a blue gradient, banded and
dithered, inside a bevelled white frame with rounded corners.
"""
import math

import pygame

from game import settings
from game.engine import font
from game.engine.pixel import OUTLINE

TEXT_SHADOW = (20, 22, 60)
LINE_H = 20  # pixels per line of scale-2 text
_boxes = {}


def text_width(s, scale=2):
    return font.size(str(s), scale)[0]


def text(surf, s, pos, color=settings.COLOR_TEXT, scale=2, shadow=True, align="left", outline=None):
    s = str(s)
    x, y = int(pos[0]), int(pos[1])
    w = text_width(s, scale)
    if align == "right":
        x -= w
    elif align == "center":
        x -= w // 2
    if outline:
        edge = font.render(s, outline, scale)
        o = max(1, scale // 2)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
            surf.blit(edge, (x + dx * o, y + dy * o))
        if shadow:
            surf.blit(edge, (x + o, y + 2 * o))
    elif shadow:
        surf.blit(font.render(s, TEXT_SHADOW, scale), (x + scale // 2, y + scale // 2))
    surf.blit(font.render(s, color, scale), (x, y))
    return w


def wrap(s, width, scale=2):
    """Split a string into lines that fit in `width` pixels."""
    lines = []
    for para in str(s).split("\n"):
        line = ""
        for word in para.split(" "):
            trial = (line + " " + word).strip()
            if text_width(trial, scale) <= width:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def _make_box(w, h, top, bottom):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    # Banded gradient with a dithered seam between bands.
    band = 6
    bands = max(1, (h - 8) // band + 1)
    colors = []
    for i in range(bands):
        t = i / max(1, bands - 1)
        colors.append(tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3)))
    for i, c in enumerate(colors):
        s.fill(c, (4, 4 + i * band, w - 8, band))
        if i + 1 < len(colors):
            nxt = colors[i + 1]
            y = 4 + i * band + band - 1
            for x in range(4 + (i % 2), w - 4, 2):
                s.set_at((x, y), nxt)
    # Bevelled frame of tarnished brass: dark edge, lit rim, shaded rim, dark inner line.
    frame = [(0, OUTLINE), (1, (186, 156, 96)), (2, (112, 88, 54)), (3, (10, 10, 16))]
    for inset, c in frame:
        pygame.draw.rect(s, c, (inset, inset, w - 2 * inset, h - 2 * inset), 1)
    # Round the corners off.
    for cx, cy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        sx = 1 if cx == 0 else -1
        sy = 1 if cy == 0 else -1
        for dx, dy in ((0, 0), (sx, 0), (0, sy)):
            s.set_at((cx + dx, cy + dy), (0, 0, 0, 0))
        s.set_at((cx + sx, cy + sy), OUTLINE)
        s.set_at((cx + 2 * sx, cy + sy), OUTLINE)
        s.set_at((cx + sx, cy + 2 * sy), OUTLINE)
    # A rivet in each corner.
    for cx, cy in ((5, 5), (w - 7, 5), (5, h - 7), (w - 7, h - 7)):
        s.fill((112, 88, 54), (cx, cy, 2, 2))
        s.set_at((cx, cy), (214, 186, 122))
    return s


def box(surf, rect, top=(50, 48, 62), bottom=(16, 16, 26)):
    rect = pygame.Rect(rect)
    key = (rect.w, rect.h, top, bottom)
    if key not in _boxes:
        _boxes[key] = _make_box(rect.w, rect.h, top, bottom)
    surf.blit(_boxes[key], rect.topleft)
    return rect


def bar(surf, rect, frac, color):
    """A gauge with a dark trough, a coloured fill and a highlight line."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, OUTLINE, rect)
    inner = rect.inflate(-2, -2)
    pygame.draw.rect(surf, (24, 22, 32), inner)
    filled = inner.copy()
    filled.width = max(0, round(inner.width * max(0.0, min(1.0, frac))))
    if filled.width:
        dark = tuple(int(c * 0.6) for c in color)
        light = tuple(min(255, int(c + (255 - c) * 0.5)) for c in color)
        pygame.draw.rect(surf, color, filled)
        surf.fill(light, (filled.x, filled.y, filled.width, 1))
        surf.fill(dark, (filled.x, filled.bottom - 1, filled.width, 1))


_cursor = None


def cursor(surf, x, y, t=None):
    """A white pointer with a dark outline that bobs left and right."""
    global _cursor
    if _cursor is None:
        _cursor = pygame.Surface((10, 13), pygame.SRCALPHA)
        rows = ["#.......",
                "##......",
                "#W#.....",
                "#WW#....",
                "#WWW#...",
                "#WWWW#..",
                "#WWGG#..",
                "#WGG#...",
                "#GG#....",
                "#G#.....",
                "##......"]
        colors = {"#": OUTLINE, "W": (252, 252, 252), "G": (178, 184, 210)}
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in colors:
                    _cursor.set_at((i + 1, j + 1), colors[ch])
    if t is None:
        t = pygame.time.get_ticks() / 1000
    bob = round(math.sin(t * 8) * 1.5)
    surf.blit(_cursor, (x + bob, y))


class Menu:
    """A vertical list the player moves through with up/down."""

    def __init__(self, options, enabled=None):
        self.options = list(options)
        self.enabled = enabled or [True] * len(self.options)
        self.index = 0

    def update(self, inp):
        """Returns the chosen index, -1 if cancelled, or None."""
        if not self.options:
            return -1 if inp.pressed("cancel") else None
        if inp.pressed("up"):
            self.index = (self.index - 1) % len(self.options)
        if inp.pressed("down"):
            self.index = (self.index + 1) % len(self.options)
        if inp.pressed("confirm") and self.enabled[self.index]:
            return self.index
        if inp.pressed("cancel"):
            return -1
        return None

    def chosen(self, inp):
        """Like update, but returns the option's own words, or None."""
        choice = self.update(inp)
        return self.options[choice] if choice is not None and choice >= 0 else None

    def draw(self, surf, x, y, line_h=LINE_H, scale=2):
        for i, opt in enumerate(self.options):
            color = settings.COLOR_TEXT if self.enabled[i] else settings.COLOR_DIM
            text(surf, opt, (x + 16, y + i * line_h), color, scale)
            if i == self.index:
                cursor(surf, x, y + i * line_h)
