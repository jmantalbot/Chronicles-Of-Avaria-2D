"""Text, windows, bars and menus shared by every scene.

Windows are dark boards in a carved wooden frame, stitched with gold: the flat
colours and warm brown outline of the cast.
"""
import math

import pygame

from game import settings, words
from game.engine import font

LINE = (38, 20, 14)
TEXT_SHADOW = (30, 16, 12)
WOOD, SEAM = (70, 44, 33), (58, 35, 26)
FRAME, FRAME_DARK = (141, 90, 52), (100, 60, 35)
STITCH, STITCH_DARK = (236, 196, 102), (196, 145, 60)
PEG = (181, 64, 47)
LINE_H = 20  # pixels per line of scale-2 text
MARKS = {"placeholder": (232, 96, 72), "adapted": (240, 200, 104), "yours": (138, 190, 90)}  # see game/words.py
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


def mark(surf, line, pos, align="left"):
    """Show whose words a line is, and where it stands in data/, while F2 is on."""
    whose = words.whose(line) if words.showing else None
    if whose:
        first, *others = words.places()[line]
        label = f"{words.LABELS[whose]}  {first}" + (f" and {len(others)} more" if others else "")
        text(surf, label, pos, MARKS[whose], scale=1, align=align, outline=LINE)


def dot(surf, line, pos):
    """The same as mark, where there is only room for its colour."""
    whose = words.whose(line) if words.showing else None
    if whose:
        surf.fill(LINE, (pos[0] - 1, pos[1] - 1, 6, 6))
        surf.fill(MARKS[whose], (*pos, 4, 4))


def _make_box(w, h):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill(WOOD)
    for y in range(20, h - 6, 18):  # the seams between the boards
        s.fill(SEAM, (6, y, w - 12, 1))
    for inset, lit, shaded in ((0, LINE, LINE), (1, LINE, LINE), (2, FRAME, FRAME_DARK), (3, FRAME, FRAME_DARK),
                               (4, FRAME, FRAME_DARK), (5, LINE, LINE)):
        iw, ih = w - 2 * inset, h - 2 * inset
        s.fill(lit, (inset, inset, iw, 1))
        s.fill(lit, (inset, inset, 1, ih))
        s.fill(shaded, (inset, h - 1 - inset, iw, 1))
        s.fill(shaded, (w - 1 - inset, inset, 1, ih))
    # A row of painted stitches along the top and bottom of the frame.
    for x in range(w // 2 % 8 + 8, w - 10, 8):
        for y, color in ((3, STITCH), (h - 4, STITCH_DARK)):
            s.fill(color, (x - 1, y, 3, 1))
            s.fill(color, (x, y - 1, 1, 3))
    for cx, sx in ((0, 1), (w - 1, -1)):  # rounded corners, each with a red peg
        for cy, sy in ((0, 1), (h - 1, -1)):
            for dx, dy in ((0, 0), (1, 0), (0, 1)):
                s.set_at((cx + dx * sx, cy + dy * sy), (0, 0, 0, 0))
            s.fill(PEG, (min(cx + 2 * sx, cx + 4 * sx), min(cy + 2 * sy, cy + 4 * sy), 3, 3))
    return s


def box(surf, rect):
    rect = pygame.Rect(rect)
    if rect.size not in _boxes:
        _boxes[rect.size] = _make_box(*rect.size)
    surf.blit(_boxes[rect.size], rect.topleft)
    return rect


def bar(surf, rect, frac, color):
    """A gauge with a dark trough, a coloured fill and a highlight line."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, LINE, rect)
    inner = rect.inflate(-2, -2)
    pygame.draw.rect(surf, (44, 26, 20), inner)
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
    """A gold pointer with a dark outline that bobs left and right."""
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
        colors = {"#": LINE, "W": (236, 196, 102), "G": (196, 145, 60)}
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in colors:
                    _cursor.set_at((i + 1, j + 1), colors[ch])
    if t is None:
        t = pygame.time.get_ticks() / 1000
    bob = round(math.sin(t * 8) * 1.5)
    surf.blit(_cursor, (x + bob, y))


class Menu:
    """A vertical list the player moves through with up/down, or several side by side with this many rows."""

    def __init__(self, options, enabled=None, rows=0):
        self.options = list(options)
        self.enabled = enabled or [True] * len(self.options)
        self.index = 0
        self.rows = rows or len(self.options)
        self.column = max((text_width(o) for o in self.options), default=0) + 28  # how wide each one is

    def size(self):
        """The room its box needs."""
        columns = -(-len(self.options) // max(1, self.rows))
        return max(150, self.column * columns + 16), 22 + LINE_H * min(self.rows, len(self.options))

    def update(self, inp):
        """Returns the chosen index, -1 if cancelled, or None."""
        if not self.options:
            return -1 if inp.pressed("cancel") else None
        if inp.pressed("up"):
            self.index = (self.index - 1) % len(self.options)
        if inp.pressed("down"):
            self.index = (self.index + 1) % len(self.options)
        for way, step in (("left", -self.rows), ("right", self.rows)):
            if inp.pressed(way) and 0 <= self.index + step < len(self.options):
                self.index += step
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
            left, top = x + i // self.rows * self.column, y + i % self.rows * line_h
            text(surf, opt, (left + 16, top), color, scale)
            if i == self.index:
                cursor(surf, left, top)
