"""Text, window boxes, bars and menus shared by every scene.

Drop a pixel font (.ttf) into assets/fonts/ and set FONT_FILE to use it;
until then pygame's built-in font is drawn without antialiasing.
"""
import pygame

from game import settings

FONT_FILE = None  # e.g. settings.ASSETS / "fonts" / "MyPixelFont.ttf"
_fonts = {}


def font(size=16):
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(FONT_FILE, size)
    return _fonts[size]


def text(surf, s, pos, color=settings.COLOR_TEXT, size=16, shadow=True, align="left"):
    f = font(size)
    img = f.render(str(s), False, color)
    x, y = pos
    if align == "right":
        x -= img.get_width()
    elif align == "center":
        x -= img.get_width() // 2
    if shadow:
        surf.blit(f.render(str(s), False, (0, 0, 0)), (x + 1, y + 1))
    surf.blit(img, (x, y))
    return img.get_width()


def wrap(s, width, size=16):
    """Split a string into lines that fit in `width` pixels."""
    f = font(size)
    lines = []
    for para in s.split("\n"):
        line = ""
        for word in para.split(" "):
            trial = (line + " " + word).strip()
            if f.size(trial)[0] <= width:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def box(surf, rect):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, settings.COLOR_BOX, rect, border_radius=4)
    pygame.draw.rect(surf, settings.COLOR_BOX_BORDER, rect, 2, border_radius=4)
    return rect


def bar(surf, rect, frac, color):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, (20, 20, 30), rect)
    inner = rect.inflate(-2, -2)
    inner.width = max(0, int(inner.width * max(0.0, min(1.0, frac))))
    pygame.draw.rect(surf, color, inner)


def cursor(surf, x, y):
    """A small pointing triangle, like the hand cursor in old RPG menus."""
    pygame.draw.polygon(surf, settings.COLOR_HILITE, [(x, y), (x + 7, y + 5), (x, y + 10)])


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

    def draw(self, surf, x, y, line_h=20, size=16):
        for i, opt in enumerate(self.options):
            color = settings.COLOR_TEXT if self.enabled[i] else settings.COLOR_DIM
            text(surf, opt, (x + 14, y + i * line_h), color, size)
            if i == self.index:
                cursor(surf, x, y + i * line_h + 3)
