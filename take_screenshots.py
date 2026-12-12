import sys, os, importlib

ROOT = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(ROOT, "source")
OUT = os.path.join(ROOT, "report", "images")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, SOURCE)
os.chdir(SOURCE)  # تا import های داخل source کار کنند

import pygame
import pacman
from levels import LEVELS

pygame.init()
screen = pygame.display.set_mode((pacman.WIDTH, pacman.HEIGHT))
pygame.display.set_caption("Screenshot tool - do not submit")

module = importlib.import_module("search")
ALGOS = ["BFS", "DFS", "UCS", "Greedy", "A*"]

for idx, level in enumerate(LEVELS):
    game = pacman.PacmanGame(screen, module, idx)
    for algo in ALGOS:
        game.reset()
        game.run_algorithm(algo)
        game.draw()
        safe = algo.replace("*", "star")
        fname = f"{idx+1:02d}_{level.key}_{safe}.png"
        pygame.image.save(screen, os.path.join(OUT, fname))
        print("saved:", fname)

pygame.quit()
print("done ->", OUT)