"""Whose words are these? Tells the author's own text from text still waiting to be rewritten.

data/placeholders.json lists every line an agent wrote or adapted, exactly as it
stands in data/. Rewrite a line there and it no longer matches the list, so it
counts as the author's: nothing else needs to be updated.

Run `python -m game.words` to list what is left to write.
"""
from functools import cache
import json
import re

from game import data, settings

STRING = re.compile(r'"(?:[^"\\]|\\.)*"')
LABELS = {"placeholder": "Placeholder", "adapted": "Adapted", "yours": "Yours"}
showing = False  # F2, and on from the start with --dev


@cache
def _unwritten():
    return {line: kind for kind, lines in data.load("placeholders").items() for line in lines}


@cache
def places():
    """Each text in data/, with every file and line it stands on."""
    found = {}
    for path in sorted(settings.DATA.rglob("*.json")):
        if path.stem != "placeholders":
            for number, row in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for string in dict.fromkeys(STRING.findall(row)):
                    found.setdefault(json.loads(string), []).append(f"{path.stem}.json:{number}")
    return found


def whose(line):
    """"placeholder", "adapted" or "yours"; None for text that isn't in data/."""
    return _unwritten().get(line, "yours") if line in places() else None


def main():
    for kind, label in LABELS.items():
        left = [line for line, k in _unwritten().items() if k == kind and line in places()]
        if left:
            print(f"\n{label}: {len(left)}")
            for line in left:
                print(f"  {places()[line][0]}  {line}")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    main()
