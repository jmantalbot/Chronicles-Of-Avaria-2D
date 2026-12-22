"""Loads the JSON files in data/. Game content lives there, not in code."""
import json
from functools import cache

from game import settings


@cache
def load(name):
    with open(settings.DATA / f"{name}.json", encoding="utf-8") as f:
        return json.load(f)


def party():
    return load("party")


def enemies():
    return load("enemies")


def weapons():
    return load("weapons")


def stat_points():
    """What one point, earned at each level, can buy."""
    return load("stat_points")


def eldera():
    return load("eldera")


def skills():
    """Trained moves that cost MP. Unlike the Lingua Eldera, they strike as a weapon does."""
    return load("skills")


def items():
    return load("items")


@cache
def story():
    """Every story scene, in file order. See docs/decisions/0002-story-scenes-as-data.md."""
    return [s for p in sorted((settings.DATA / "story").glob("*.json")) for s in load(f"story/{p.stem}")]


def map_data(map_id):
    return load(f"maps/{map_id}")
