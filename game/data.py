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


def eldera():
    return load("eldera")


def items():
    return load("items")


def map_data(map_id):
    return load(f"maps/{map_id}")
