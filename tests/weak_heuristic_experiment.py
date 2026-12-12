"""Analysis only: effect of heuristic quality. Temporarily replaces search.heuristic by a weak Manhattan heuristic."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS
import search
strong = search.heuristic
def weak(problem, state):
    """Manhattan distance to the nearest remaining pellet/fruit (exit if none): admissible and consistent but uninformed about walls/slow tiles/tour."""
    pts = [p for i, p in enumerate(problem.get_pellet_positions()) if not (state.pellets >> i) & 1]
    pts += [p for i, p in enumerate(problem.get_fruit_positions()) if not (state.fruits >> i) & 1]
    pts = pts or [problem.get_goal_position()]
    return min(abs(state.x - x) + abs(state.y - y) for x, y in pts)
print(f"{'map':<10}{'algo':<8}{'heuristic':<9}{'cost':>7}{'expanded':>10}")
for key in ('heuristic', 'costs', 'poison', 'fruits', 'classic'):
    lv = [l for l in LEVELS if l.key == key][0]
    ucs = run(lv, 'UCS'); print(f"{key:<10}{'UCS':<8}{'-':<9}{ucs.cost:>7.1f}{ucs.expanded:>10}")
    for name, h in (('weak', weak), ('strong', strong)):
        search.heuristic = h
        for algo in ('A*', 'Greedy'):
            r = run(lv, algo)
            print(f"{key:<10}{algo:<8}{name:<9}{r.cost:>7.1f}{r.expanded:>10}  {r.message if not r.found else ''}")
        search.heuristic = strong
