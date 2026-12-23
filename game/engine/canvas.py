"""Drawing tools for the full-screen story pictures: smooth curves, soft dithered shade, and hair.

Everything keeps hard pixel edges, like the sprites. Points go through the canvas's own
scale, turn and shift, so a head can be drawn once and then tilted or moved.
"""
import math
from contextlib import contextmanager
from functools import cache

import pygame

from game.engine.backdrops import BAYER
from game.engine.pixel import rnd


def curve(pts, closed=False, steps=8):
    """A smooth line through every point. A point given twice makes a corner."""
    n = len(pts)
    out = []
    for i in range(n if closed else n - 1):
        if closed:
            a, b, c, d = (pts[(i + k) % n] for k in (-1, 0, 1, 2))
        else:
            a, b, c, d = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n - 1, i + 2)]
        for s in range(steps):
            t = s / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - u) * t * t
                                    + (3 * q - p - 3 * r + u) * t ** 3)
                             for p, q, r, u in zip(a, b, c, d, strict=True)))
    if not closed:
        out.append(tuple(pts[-1]))
    return out


def between(a, b, t):
    """The colour, point or line part of the way from a to b."""
    if isinstance(a[0], (tuple, list)):
        return [between(p, q, t) for p, q in zip(a, b, strict=True)]
    return tuple(p + (q - p) * t for p, q in zip(a, b, strict=True))


@cache
def _screen(w, h):
    """The dither pattern as see-through steps, to take away from a soft edge."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(4):
        for x in range(4):
            s.set_at((x, y), (0, 0, 0, 8 + BAYER[y][x] * 15))
    for size in (4 << k for k in range(10)):
        s.blit(s, (size, 0), (0, 0, size, size))
        s.blit(s, (0, size), (0, 0, 2 * size, size))
    return s


class Canvas:
    def __init__(self, w, h):
        self.img = pygame.Surface((w, h), pygame.SRCALPHA)
        self.place()

    def place(self, x=0, y=0, scale=1.0, turn=0.0):
        """Draw from here on around (x, y), scaled, and turned clockwise by some degrees."""
        self.x, self.y, self.scale = x, y, scale
        self.cos, self.sin = math.cos(math.radians(turn)) * scale, math.sin(math.radians(turn)) * scale

    def at(self, p):
        return self.x + p[0] * self.cos - p[1] * self.sin, self.y + p[0] * self.sin + p[1] * self.cos

    def shape(self, color, pts, smooth=True):
        pts = curve(pts, closed=True) if smooth else pts
        pygame.draw.polygon(self.img, color, [self.at(p) for p in pts])

    def oval(self, color, x, y, rx, ry=None):
        ry = ry or rx
        self.shape(color, [(x + rx * math.cos(a * math.pi / 8), y + ry * math.sin(a * math.pi / 8))
                           for a in range(16)])

    def line(self, color, pts, width=1.0, end=None):
        """A stroke that swells or tapers from `width` to `end`."""
        pts = [self.at(p) for p in curve(pts)]
        width, end = width * self.scale, (width if end is None else end) * self.scale
        if max(width, end) < 1.6:
            pygame.draw.lines(self.img, color, False, pts)
            return
        left, right = [], []
        for i, (x, y) in enumerate(pts):
            (ax, ay), (bx, by) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            size = math.hypot(bx - ax, by - ay) or 1
            half = (width + (end - width) * i / (len(pts) - 1)) / 2 / size
            left.append((x - (by - ay) * half, y + (bx - ax) * half))
            right.append((x + (by - ay) * half, y - (bx - ax) * half))
        pygame.draw.polygon(self.img, color, left + right[::-1])

    def _dither(self, soft, color, light):
        soft.blit(_screen(*soft.get_size()), (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
        dots = pygame.mask.from_surface(soft, 0).to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))
        self.img.blit(dots, (0, 0), special_flags=pygame.BLEND_RGB_ADD if light else 0)

    def soft(self, color, pts, blur=6, strength=255, light=False):
        """A shape whose edge breaks up into dither. As `light`, it brightens what is there."""
        s = pygame.Surface(self.img.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(s, (0, 0, 0, strength), [self.at(p) for p in curve(pts, closed=True)])
        self._dither(pygame.transform.box_blur(pygame.transform.box_blur(s, blur), blur), color, light)

    def fade(self, colors, top=0, bottom=None):
        """Bands of colour down the canvas, melting into each other."""
        w, h = self.img.get_size()
        bottom = h if bottom is None else bottom
        step = (bottom - top) / (len(colors) - 1)
        self.img.fill(colors[0], (0, top, w, bottom - top))
        for i, color in enumerate(colors[1:]):
            column = pygame.Surface((1, h), pygame.SRCALPHA)
            for y in range(h):
                column.set_at((0, y), (0, 0, 0, round(255 * min(1, max(0, (y - top - i * step) / step)))
                                       if y < bottom else 0))
            self._dither(pygame.transform.scale(column, (w, h)), color, False)

    def light_with(self, color, rim=None, dx=0, dy=0):
        """Put everything drawn so far in this light, with a bright edge on the side it comes from."""
        self.img.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
        if rim:
            edge = pygame.mask.from_surface(self.img)
            edge.erase(edge.copy(), (dx, dy))
            self.img.blit(edge.to_surface(setcolor=rim, unsetcolor=(0, 0, 0, 0)), (0, 0),
                          special_flags=pygame.BLEND_RGB_ADD)

    @contextmanager
    def inside(self, pts, smooth=True):
        """Whatever is drawn in here shows only within this shape."""
        whole, self.img = self.img, pygame.Surface(self.img.get_size(), pygame.SRCALPHA)
        yield
        cut = pygame.Surface(whole.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(cut, (255, 255, 255, 255),
                            [self.at(p) for p in (curve(pts, closed=True) if smooth else pts)])
        self.img.blit(cut, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        whole.blit(self.img, (0, 0))
        self.img = whole

    def leaf(self, color, pts, width):
        """A lock: narrow at the root, widest past the middle, and pointed at its tip."""
        pts = curve(pts)
        left, right = [], []
        for i, (x, y) in enumerate(pts):
            (ax, ay), (bx, by) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            size = math.hypot(bx - ax, by - ay) or 1
            half = width / 2 * math.sin(math.pi * (0.12 + 0.88 * i / (len(pts) - 1)) ** 1.1) / size
            left.append((x - (by - ay) * half, y + (bx - ax) * half))
            right.append((x + (by - ay) * half, y - (bx - ax) * half))
        pygame.draw.polygon(self.img, color, [self.at(p) for p in left + right[::-1]])

    def hair(self, colors, first, last, count, width=3.0, key="hair", wave=0.0):
        """Strands flowing from one guide line across to another. Neighbours share a shade, so they read as locks."""
        r = rnd(key)
        phase = r.uniform(0, 6)
        order = [min(1.0, max(0.0, (i + r.uniform(-0.6, 0.6)) / max(1, count - 1))) for i in range(count)]
        for t in r.sample(order, count):
            line = between(first, last, t)
            line[-1] = between(line[-1], line[-2], r.uniform(0, 0.8))  # no two end together
            line = [(x + wave * k / len(line) * math.sin(y / 26 + phase + t * 2.4), y) for k, (x, y) in enumerate(line)]
            tone = 0.5 + 0.34 * math.sin(phase + t * count * 0.5) + r.uniform(-0.2, 0.2)
            color = colors[min(len(colors) - 1, max(0, int(tone * len(colors))))]
            self.line(color, line, width * r.uniform(0.6, 1.3), 0.6)
