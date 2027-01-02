"""Chronicles of Avaria: a 2D top-down, turn-based RPG.

Run with:  .venv\\Scripts\\python main.py
Add --dev for a Chapters menu that starts at any scene of the story, and to see whose words each line is (F2).
"""
import sys

from game import settings, words
from game.engine.app import App
from game.scenes.title import Title


def main():
    settings.DEV = words.showing = "--dev" in sys.argv
    app = App()
    app.run(Title(app))


if __name__ == "__main__":
    main()
