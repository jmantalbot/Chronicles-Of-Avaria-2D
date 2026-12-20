"""The bitmap pixel font, read from assets/fonts/avaria_font.txt.

Text is drawn at a whole-number scale (2 for body text) so every font pixel
stays a crisp square.
"""
import pygame

from game import settings

FONT_FILE = settings.ASSETS / "fonts" / "avaria_font.txt"
GLYPH_H = 9      # 7 rows above the baseline, 2 below
SPACING = 1      # blank column between letters
_glyphs = None
_cache = {}


def _load():
    glyphs, ch, rows = {}, None, []
    for line in FONT_FILE.read_text(encoding="utf-8").splitlines() + [""]:
        if line.startswith("#") and ch is None:
            continue
        if line.startswith("[") and line.endswith("]") and len(line) >= 3:
            ch, rows = line[1:-1], []
            ch = " " if ch == "space" else ch
        elif line.strip() == "" and ch is not None:
            glyphs[ch] = rows
            ch = None
        elif ch is not None:
            rows.append(line)
    return glyphs


def glyphs():
    global _glyphs
    if _glyphs is None:
        _glyphs = _load()
    return _glyphs


def _glyph_width(ch):
    rows = glyphs().get(ch) or glyphs()["?"]
    return max(len(r) for r in rows)


def size(text, scale=2):
    if not text:
        return 0, GLYPH_H * scale
    w = sum(_glyph_width(c) + SPACING for c in text) - SPACING
    return w * scale, GLYPH_H * scale


def render(text, color, scale=2):
    """A transparent surface with `text` drawn in one colour."""
    key = (text, tuple(color), scale)
    if key in _cache:
        return _cache[key]
    w, _ = size(text, 1)
    surf = pygame.Surface((max(1, w), GLYPH_H), pygame.SRCALPHA)
    x = 0
    for c in text:
        rows = glyphs().get(c) or glyphs()["?"]
        for y, row in enumerate(rows[:GLYPH_H]):
            for i, px in enumerate(row):
                if px == "#":
                    surf.set_at((x + i, y), color)
        x += _glyph_width(c) + SPACING
    if scale != 1:
        surf = pygame.transform.scale(surf, (surf.get_width() * scale, GLYPH_H * scale))
    if len(_cache) > 2000:
        _cache.clear()
    _cache[key] = surf
    return surf
