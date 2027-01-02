"""The marks that tell the author's own lines from placeholders."""
import pygame
import pytest

from game import data, words
from game.scenes.dialogue import Dialogue


@pytest.fixture
def line(monkeypatch):
    """A line that stands in data/, whoever wrote it."""
    monkeypatch.setattr(words, "showing", True)
    line = data.load("defeat")[0]["lines"][0]
    yield line
    words._unwritten.cache_clear()
    words.places.cache_clear()


def _listed(monkeypatch, **lists):
    monkeypatch.setattr(words.data, "load", lambda name: lists)
    words._unwritten.cache_clear()


def test_a_listed_line_is_a_placeholder_until_it_is_rewritten(line, monkeypatch):
    _listed(monkeypatch, placeholder=[line], adapted=[])
    assert words.whose(line) == "placeholder"
    _listed(monkeypatch, placeholder=["What it said before."], adapted=[])
    assert words.whose(line) == "yours"
    assert words.whose("Target: Old Wolf") is None  # not from data/


def test_a_mark_says_where_the_line_stands(line):
    file, number = words.places()[line][0].split(":")
    path = next(words.settings.DATA.rglob(file))
    assert line in path.read_text(encoding="utf-8").splitlines()[int(number) - 1].replace('\\"', '"')


def test_f2_shows_and_hides_the_marks(app, line):
    app.push(Dialogue(app, [line]))

    def frame():
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F2))
        app.step(0)
        return words.showing, pygame.image.tobytes(app.screen, "RGB")
    (off, plain), (on, marked) = frame(), frame()
    assert not off and on and plain != marked
