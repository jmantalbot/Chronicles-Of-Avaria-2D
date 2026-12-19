"""Chronicles of Avaria: a 2D top-down, turn-based RPG.

Run with:  .venv\\Scripts\\python main.py
"""
from game.engine.app import App
from game.scenes.title import Title


def main():
    app = App()
    app.run(Title(app))


if __name__ == "__main__":
    main()
