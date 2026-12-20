"""Small pixel-art helpers: palettes, outlines, dithering.

The look these aim for is the SNES/GBA one: a few hand-picked shades per
material, light from the upper left, a dark outline around every sprite, and
checkerboard dithering where two shades meet.
"""
import random

import pygame

OUTLINE = (22, 18, 34)


def rnd(*key):
    """A random generator that gives the same numbers for the same key, every run."""
    return random.Random("/".join(map(str, key)))


def fill(s, color, x, y, w=1, h=1):
    s.fill(color, (x, y, w, h))


def dither(s, color, rect, phase=0):
    """Checkerboard of `color` over `rect`: half the pixels, for soft transitions."""
    x0, y0, w, h = rect
    for y in range(y0, y0 + h):
        for x in range(x0 + (y + phase) % 2, x0 + w, 2):
            if 0 <= x < s.get_width() and 0 <= y < s.get_height():
                s.set_at((x, y), color)


def outline(img, color=OUTLINE, sides=(1, 1, 1, 1)):
    """Return a copy of `img` with a 1-pixel outline around its opaque pixels.

    `img` should have one transparent pixel of margin on each side it is outlined.
    """
    mask = pygame.mask.from_surface(img)
    sil = mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    left, right, up, down = sides
    for dx, dy, on in ((-1, 0, left), (1, 0, right), (0, -1, up), (0, 1, down)):
        if on:
            out.blit(sil, (dx, dy))
    out.blit(img, (0, 0))
    return out


def silhouette(img, color):
    """The sprite's shape in one flat colour (for hit flashes and shadows)."""
    return pygame.mask.from_surface(img).to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))


def shade_box(s, ramp, x, y, w, h):
    """A box lit from the upper left: ramp is [dark, mid, light] (or longer)."""
    dark, mid, light = ramp[0], ramp[len(ramp) // 2], ramp[-1]
    fill(s, mid, x, y, w, h)
    fill(s, light, x, y, w, 1)
    fill(s, light, x, y, 1, h)
    fill(s, dark, x, y + h - 1, w, 1)
    fill(s, dark, x + w - 1, y, 1, h)


def ellipse_pixels(cx, cy, rx, ry):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if ((x - cx) / max(rx, 0.5)) ** 2 + ((y - cy) / max(ry, 0.5)) ** 2 <= 1.0:
                yield x, y


def shadow(w, h, alpha=90, color=(30, 40, 80)):
    """A soft oval shadow to put under characters and objects."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for x, y in ellipse_pixels((w - 1) / 2, (h - 1) / 2, w / 2, h / 2):
        s.set_at((x, y), (*color, alpha))
    return s
