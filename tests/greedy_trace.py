"""Trace h(n) and the real cost paid along the Greedy plan of the 'heuristic' map (analysis only)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS
lv = [l for l in LEVELS if l.key == 'heuristic'][0]
world = World(lv); prob = PacmanSearchProblem(world, world.initial_state(), 10**6)
r = run(lv, 'Greedy'); s = world.initial_state(); total = 0.0
print('plan:', ''.join(r.actions))
print(f"{'step':>4} {'act':>3} {'pos':>8} {'step_cost':>9} {'g':>6} {'h':>6} {'h-drop':>7}")
prev_h = search.heuristic(prob, s)
for i, a in enumerate(r.actions, 1):
    s, c = world.step(s, a); total += c; h = search.heuristic(prob, s)
    print(f"{i:>4} {a:>3} {str((s.x, s.y)):>8} {c:>9.1f} {total:>6.1f} {h:>6.1f} {prev_h - h:>7.1f}")
    prev_h = h
print('--- tie check at the first decision where Greedy entered a slow tile')
s = world.initial_state()
for a in r.actions:
    nxt, c = world.step(s, a)
    if c == 5.0:
        print('state', (s.x, s.y), 'entered slow tile with action', a)
        for act, ch, k in world.neighbors(s):
            print(f'   option {act}: -> {(ch.x, ch.y)}  step_cost={k}  h={search.heuristic(prob, ch)}')
        break
    s = nxt
