"""Analysis only: how long does the one-time heuristic model build take on each map?"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS
print(f"{'map':<10}{'model build (ms)':>18}{'Greedy total (ms)':>20}{'A* total (ms)':>16}")
for lv in LEVELS:
    world = World(lv); prob = PacmanSearchProblem(world, world.initial_state(), 10**7)
    t = time.perf_counter(); search._HeuristicModel(prob); b = (time.perf_counter() - t) * 1000
    g = run(lv, 'Greedy').elapsed_ms; a = run(lv, 'A*').elapsed_ms
    print(f"{lv.key:<10}{b:>18.2f}{g:>20.1f}{a:>16.1f}")
