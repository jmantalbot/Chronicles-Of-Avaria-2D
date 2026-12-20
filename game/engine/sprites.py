"""Overworld and battle characters: 32 wide, 48 tall, feet on the bottom row.

`person(look, facing, frame)`: facing is down/left/right/up, frame is 0 (standing),
1 or 2 (the two walking steps). `look` comes from data/party.json or a map's NPC.
"""
import pygame

from game.engine.pixel import OUTLINE, fill, outline

W, H = 32, 48

DEFAULT = {
    "skin": [244, 204, 172], "hair": [120, 80, 50], "eyes": [50, 36, 30],
    "body": [70, 90, 140], "legs": [62, 54, 50], "boots": [70, 44, 34],
}


def _ramp(rgb):
    r, g, b = rgb
    dark = (int(r * 0.58), int(g * 0.56), int(min(255, b * 0.66 + 16)))
    light = (min(255, int(r + (255 - r) * 0.35 + 6)), min(255, int(g + (255 - g) * 0.32 + 4)),
             min(255, int(b + (255 - b) * 0.22)))
    return [dark, tuple(rgb), light]


def _get(look, key):
    return tuple(look.get(key, DEFAULT.get(key, (200, 0, 200))))


def person(look, facing="down", frame=0):
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    skin, hair = _ramp(_get(look, "skin")), _ramp(_get(look, "hair"))
    body, legs = _ramp(_get(look, "body")), _ramp(_get(look, "legs"))
    boots = _ramp(tuple(look.get("boots", DEFAULT["boots"])))
    cloak = _ramp(tuple(look["cloak"])) if "cloak" in look else None
    eyes = _get(look, "eyes")
    side = facing in ("left", "right")
    step = {0: 0, 1: 1, 2: -1}[frame]
    bob = 1 if frame else 0  # the body dips on each step

    # Legs and boots.
    if side:
        for i, off in enumerate((step * 3, -step * 3)):
            x = 13 + off
            shade = legs if i == 0 else [legs[0], legs[0], legs[1]]
            fill(s, shade[1], x, 35, 6, 8)
            fill(s, shade[0], x + 5, 35, 1, 8)
            fill(s, boots[1] if i == 0 else boots[0], x, 42, 7, 4)
            fill(s, boots[2], x, 42, 6, 1)
    else:
        for i, x in enumerate((11, 17)):
            lift = (step if i == 0 else -step)
            h = 8 - max(0, lift)
            fill(s, legs[1], x, 35, 5, h)
            fill(s, legs[0], x + 4, 35, 1, h)
            fill(s, boots[1], x, 35 + h - 1, 5, 4)
            fill(s, boots[2], x, 35 + h - 1, 5, 1)

    # Cloak behind the body.
    top = 20 + bob
    if cloak and facing != "down":
        fill(s, cloak[1], 8, top, 16, 16)
        fill(s, cloak[0], 8, top + 14, 16, 2)
    # Torso, belt.
    tw, tx = (12, 10) if side else (14, 9)
    fill(s, body[1], tx, top, tw, 16)
    fill(s, body[2], tx, top, 2, 16)
    fill(s, body[0], tx + tw - 2, top, 2, 16)
    fill(s, body[0], tx, top + 15, tw, 1)
    if look.get("belt", True):
        fill(s, (60, 40, 30), tx, top + 9, tw, 2)
        fill(s, (210, 170, 70), tx + tw // 2 - 1, top + 9, 2, 2)
    if cloak and facing == "down":
        fill(s, cloak[1], 7, top, 4, 15)
        fill(s, cloak[0], 21, top, 4, 15)
        fill(s, cloak[2], 7, top, 1, 15)
    # Arms swing opposite the legs.
    if side:
        ax = 14 - step * 2
        fill(s, body[0], ax, top + 2, 4, 10)
        fill(s, skin[1], ax, top + 12, 4, 3)
    else:
        for i, ax in enumerate((6, 23)):
            sw = step if i == 0 else -step
            fill(s, body[1] if i == 0 else body[0], ax, top + 1 + sw, 3, 10)
            fill(s, skin[1], ax, top + 11 + sw, 3, 3)

    # Head: a big chibi head, as in the old handhelds.
    hy = 4 + bob
    hx = 8
    fill(s, skin[1], hx + 1, hy + 2, 14, 14)
    fill(s, skin[1], hx, hy + 4, 16, 10)
    fill(s, skin[0], hx + 1, hy + 14, 14, 2)
    fill(s, skin[0], hx + 14, hy + 4, 2, 10)
    fill(s, skin[2], hx + 2, hy + 3, 3, 3)
    style = look.get("hair_style", "short")
    if facing == "up":
        fill(s, hair[1], hx, hy, 16, 16)
        fill(s, hair[2], hx + 2, hy + 1, 6, 3)
        fill(s, hair[0], hx, hy + 13, 16, 3)
        if style == "long":
            fill(s, hair[1], hx + 1, hy + 14, 14, 10)
            fill(s, hair[0], hx + 1, hy + 22, 14, 2)
    else:
        fill(s, hair[1], hx, hy, 16, 6)
        fill(s, hair[2], hx + 3, hy + 1, 7, 2)
        fill(s, hair[0], hx, hy + 5, 16, 1)
        if style == "bald":
            fill(s, skin[1], hx + 2, hy, 12, 4)
            fill(s, skin[2], hx + 4, hy + 1, 4, 1)
        if facing == "down":
            fill(s, hair[1], hx, hy + 5, 3, 6 if style != "long" else 18)
            fill(s, hair[1], hx + 13, hy + 5, 3, 6 if style != "long" else 18)
            for ex in (hx + 4, hx + 10):
                fill(s, OUTLINE, ex, hy + 9, 2, 3)
                fill(s, eyes, ex, hy + 10, 2, 2)
                s.set_at((ex, hy + 9), (255, 255, 255))
            fill(s, skin[0], hx + 7, hy + 14, 2, 1)
            if style == "beard":
                fill(s, hair[1], hx + 2, hy + 12, 12, 5)
                fill(s, hair[0], hx + 2, hy + 16, 12, 1)
        else:
            back = hx + 9 if facing == "left" else hx
            fill(s, hair[1], back, hy, 7, 12 if style != "long" else 22)
            fill(s, hair[0], back + (6 if facing == "left" else 0), hy + 2, 1, 10)
            ex = hx + 3 if facing == "left" else hx + 11
            fill(s, OUTLINE, ex, hy + 9, 2, 3)
            fill(s, eyes, ex, hy + 10, 2, 2)
            nose = hx - 1 if facing == "left" else hx + 16
            s.set_at((nose, hy + 11), skin[1])
            if style == "beard":
                fill(s, hair[1], hx + (1 if facing == "left" else 6), hy + 12, 9, 5)
    if look.get("ribbon") and facing != "down":
        fill(s, tuple(look["ribbon"]), hx + 6, hy + 4, 4, 2)

    img = outline(s)
    return img
