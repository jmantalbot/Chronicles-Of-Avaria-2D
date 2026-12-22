"""Background music: one looping tune at a time, from assets/music/.

Screens say every frame which tune they want; nothing happens unless it changes.
A computer with no sound, or a tune with no file, is simply quiet.
"""
import pygame

from game import settings

VOLUME = 0.45
muted = False
_playing = None


def play(name):
    global _playing
    if name == _playing or not pygame.mixer.get_init():
        return
    _playing = name
    # Your own recording (.ogg) wins over the one tools/compose.py made (.wav).
    files = [settings.ASSETS / "music" / f"{name}{ext}" for ext in (".ogg", ".wav")]
    found = next((f for f in files if f.exists()), None)
    pygame.mixer.music.stop()
    if found:
        pygame.mixer.music.load(found)
        pygame.mixer.music.set_volume(0 if muted else VOLUME)
        pygame.mixer.music.play(-1, fade_ms=500)


def toggle():
    global muted
    muted = not muted
    if pygame.mixer.get_init():
        pygame.mixer.music.set_volume(0 if muted else VOLUME)


def reset():
    """Forget what was playing, when pygame is shut down (tests do this)."""
    global _playing
    _playing = None
