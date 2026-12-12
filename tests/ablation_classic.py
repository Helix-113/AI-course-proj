"""Analysis only: remove one mechanism at a time from 'classic' and compare UCS vs A* (copies of the level; levels.py untouched)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS, Level
base = [l for l in LEVELS if l.key == 'classic'][0]
def variant(name, repl=None, ghosts=True):
    lay = list(base.layout)
    for a, b in (repl or {}).items(): lay = [r.replace(a, b) for r in lay]
    return Level(key=name, title='', aspect='', hint='', layout=lay, ghost_paths=base.ghost_paths if ghosts else [],
                 fruit_requirements=base.fruit_requirements, node_limit=2_000_000)
variants = [('classic (all mechanisms)', variant('v0')),
            ('no ghosts', variant('v1', ghosts=False)),
            ('no poison (X->.)', variant('v2', {'X': '.'})),
            ('no antidote+poison (X,A->.)', variant('v3', {'X': '.', 'A': '.'})),
            ('no discount (D->.)', variant('v4', {'D': '.'})),
            ('no slow tiles (~->.)', variant('v5', {'~': '.'})),
            ('no portals (P->.)', variant('v6', {'P': '.'})),
            ('no ghosts/poison/discount', variant('v7', {'X': '.', 'A': '.', 'D': '.'}, ghosts=False)),
            ('bare (also no slow, no portals)', variant('v8', {'X': '.', 'A': '.', 'D': '.', '~': '.', 'P': '.'}, ghosts=False))]
print(f"{'variant':<34}{'UCS exp':>9}{'A* exp':>8}{'A*/UCS':>9}{'UCS cost':>10}{'A* cost':>9}{'h(start)':>10}")
for name, lv in variants:
    u, a = run(lv, 'UCS'), run(lv, 'A*')
    world = World(lv); prob = PacmanSearchProblem(world, world.initial_state(), 10**9); h0 = search.heuristic(prob, world.initial_state())
    ratio = a.expanded / u.expanded if u.found else float('nan')
    print(f"{name:<34}{u.expanded:>9}{a.expanded:>8}{ratio:>9.4f}{u.cost:>10.1f}{a.cost:>9.1f}{h0:>10.1f}  {'' if (u.found and a.found) else u.message}", flush=True)
