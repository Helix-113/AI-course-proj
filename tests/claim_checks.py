"""Analysis only: verify two statements used in the report."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS
L = {l.key: l for l in LEVELS}
print("== poison map: poisoned actions per algorithm (action taken while poison>0)")
for a in ['UCS', 'A*', 'Greedy', 'BFS', 'DFS']:
    r = run(L['poison'], a)
    pois = sum(1 for s in r.states[:-1] if s.poison > 0)
    x_tiles = sum(1 for s in r.states if L['poison'].layout[s.y][s.x] == 'X')
    anti = sum(1 for s in r.states if L['poison'].layout[s.y][s.x] == 'A')
    print(f"{a:<7} steps={len(r.actions):<3} cost={r.cost:<5} poisoned_actions={pois} X_tiles_entered={x_tiles} antidote_entered={anti} plan={''.join(r.actions)}")
print("\n== classic A* with D: state at each Wait")
lv = L['classic']; r = run(lv, 'A*'); acts = r.actions
for i, a in enumerate(acts):
    if a == 'W':
        s = r.states[i]
        print(f"step {i+1}: W taken at {s.pos}, discount_remaining before action = {s.discount_remaining}, poison = {s.poison}")
idx = next(i for i, s in enumerate(r.states) if s.discount_collected)
print('discount collected (state index) =', idx, 'at', r.states[idx].pos)
