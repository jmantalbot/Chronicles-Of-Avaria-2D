"""Render the game's key screens to PNGs without opening a window.

    .venv\\Scripts\\python tools/screenshots.py OUT_DIR
    .venv\\Scripts\\python tools/screenshots.py OUT_DIR --tiles my_tiles.py --sprites my_sprites.py

--looks swaps in character looks from a JSON file.
--tiles/--sprites/--enemies/--backdrops load a replacement for that module of
game/engine/ from a file with the same functions, to compare art side by side.
Screens are saved at 2x so single pixels are easy to see.
"""
import argparse
import importlib.util
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _swap(module, path):
    spec = importlib.util.spec_from_file_location(f"game.engine.{module}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"game.engine.{module}"] = mod
    spec.loader.exec_module(mod)
    import game.engine as pkg
    setattr(pkg, module, mod)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    for m in ("tiles", "sprites", "battlers", "enemies", "backdrops"):
        ap.add_argument(f"--{m}")
    ap.add_argument("--looks", help="JSON file of {sprite id: look} to use instead of the data files' looks")
    args = ap.parse_args()

    import pygame
    pygame.display.init()
    pygame.display.set_mode((1, 1))
    for m in ("tiles", "sprites", "battlers", "enemies", "backdrops"):
        if getattr(args, m):
            _swap(m, getattr(args, m))

    from game import data, settings
    from game.engine import art
    from game.engine.app import App
    from game.scenes.battle import Battle
    from game.scenes.dialogue import Dialogue
    from game.scenes.pause import PauseMenu
    from game.scenes.title import Title
    from game.state import GameState

    if args.looks:
        import json
        overrides = json.loads(Path(args.looks).read_text(encoding="utf-8"))
        for d in list(data.party().values()) + data.map_data("sealenski")["npcs"]:
            if d["look"].get("sprite") in overrides:
                d["look"] = {**overrides[d["look"]["sprite"]], "sprite": d["look"]["sprite"]}

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    app = App()

    def frames(n=1):
        for _ in range(n):
            app.step(1 / 60)

    def save(name, surf=None):
        surf = surf or app.screen
        pygame.image.save(pygame.transform.scale_by(surf, 2), str(out / f"{name}.png"))

    app.push(Title(app))
    frames(30)
    save("01_title")

    app.state = GameState.new_game()
    from game.scenes.overworld import Overworld
    app.replace_all(Overworld(app))
    ow = app.scenes[-1]
    for name, map_id, pos in (("02_village_homes", "sealenski", (8, 6)),
                              ("03_village_chapel_inn", "sealenski", (25, 7)),
                              ("04_village_pier", "sealenski", (10, 12)),
                              ("05_snowy_plains", "snowy_plains", (12, 5))):
        ow.load_map(map_id, pos, "down")
        ow.fade = 0
        frames(40)
        ow.fade = 0
        frames(1)
        save(name)

    ow.load_map("sealenski", (4, 6), "down")
    frames(40)
    ow.fade = 0
    app.push(Dialogue(app, data.map_data("sealenski")["npcs"][0]["lines"], "Sierra"))
    frames(200)
    save("06_dialogue")
    app.pop()
    app.push(PauseMenu(app))
    frames(2)
    save("07_pause")
    app.pop()

    random.seed(2)
    for name, foes in (("08_battle_pirates", ["pirate_raider", "pirate_raider"]),
                       ("09_battle_aicra", ["crusada_aicra"]),
                       ("10_battle_mixed", ["pirate_brute", "pirate_raider", "crusada_aicra"])):
        app.state.map_id = "snowy_plains"
        app.push(Battle(app, foes))
        b = app.scenes[-1]
        for _ in range(400):
            if b.mode == "command" and not b.actor.is_enemy:
                break
            frames(1)
        save(name + "_command")
        b.choose_target("enemy", ("fight", None))
        frames(2)
        save(name + "_target")
        app.pop()

    # Contact sheets: every character in every direction and frame, enemies, tiles.
    looks = [d["look"] for d in data.party().values()]
    looks += [n["look"] for n in data.map_data("sealenski")["npcs"]]
    sheet = pygame.Surface((12 * 36 + 8, len(looks) * 52 + 8))
    sheet.fill((96, 120, 150))
    for row, look in enumerate(looks):
        for d, facing in enumerate(("down", "left", "right", "up")):
            for f in range(3):
                sheet.blit(art.person(look, facing, f), (8 + (d * 3 + f) * 36, 8 + row * 52))
    pygame.image.save(pygame.transform.scale_by(sheet, 3), str(out / "11_characters_x3.png"))

    sprites = sorted({d["sprite"] for d in data.enemies().values()})
    imgs = [art.enemy(s) for s in sprites]
    sheet = pygame.Surface((sum(i.get_width() + 16 for i in imgs) + 16, max(i.get_height() for i in imgs) + 32))
    sheet.fill((200, 214, 232))
    x = 16
    for img in imgs:
        sheet.blit(img, (x, 16))
        x += img.get_width() + 16
    pygame.image.save(pygame.transform.scale_by(sheet, 3), str(out / "12_enemies_x3.png"))

    bd = art.backdrop("snowfield", settings.VIEW_W, 252)
    pygame.image.save(pygame.transform.scale_by(bd, 2), str(out / "13_backdrop.png"))
    print(f"Saved screenshots to {out}")


if __name__ == "__main__":
    main()
