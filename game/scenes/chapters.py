"""Pick any scene of the story and start there. Only with main.py --dev."""
from game import data, settings
from game.engine import ui
from game.engine.app import Scene


class Chapters(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.chapters = ui.Menu([c["name"] for c in data.load("chapters")])
        self.scenes = None  # the chosen chapter's scenes

    def update(self, dt):
        menu = self.scenes or self.chapters
        choice = menu.update(self.input)
        if choice == -1:
            if self.scenes:
                self.scenes = None
            else:
                self.app.pop()
        elif choice is not None and self.scenes:
            from game import jump  # avoid an import cycle
            jump.start(self.app, self.ids[choice])
        elif choice is not None:
            story = data.load("chapters")[choice]["story"]
            self.ids = [s["id"] for s in data.load(f"story/{story}")]
            self.scenes = ui.Menu([i.replace("_", " ") for i in self.ids])

    def draw(self, surf):
        ui.box(surf, (8, 8, settings.VIEW_W - 16, settings.VIEW_H - 16))
        self.chapters.draw(surf, 24, 24)
        if self.scenes:
            self.scenes.draw(surf, 330, 24)
