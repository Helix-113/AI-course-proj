"""Writes TEXT renderings of the real plans (NOT game screenshots) for every map and algorithm."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS
out = []
for lv in LEVELS:
    out.append(f"\n##### {lv.key}: {lv.title}\n")
    for a in ALGORITHMS:
        r = run(lv, a)
        if not r.found:
            out.append(f"[{a}] {r.message} (expanded {r.expanded})\n"); continue
        world = World(lv); s = world.initial_state(); grid = [list(row) for row in lv.layout]
        for act in r.actions:
            s2, _ = world.step(s, act)
            if (s2.x, s2.y) != (s.x, s.y) and grid[s2.y][s2.x] == '.':
                grid[s2.y][s2.x] = {'U': '^', 'D': 'v', 'L': '<', 'R': '>'}[act]
            s = s2
        out.append(f"[{a}] steps={len(r.actions)} cost={r.cost} expanded={r.expanded} W={r.actions.count('W')}\n"
                   f"plan: {''.join(r.actions)}\n" + '\n'.join(''.join(row) for row in grid) + "\n")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'test_results', 'screenshots', 'text_path_renderings.txt'), 'w', encoding='utf-8').write(
    "TEXT renderings generated from the real plans. They are NOT screenshots of the pygame GUI.\n"
    "Legend: ^ v < > = arrow of the action that first entered a floor cell; other symbols are the original map.\n" + '\n'.join(out))
print('written')
