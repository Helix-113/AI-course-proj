"""Analysis only: what goes wrong if the visited set stores only (x, y) (or only some state fields)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS
from collections import deque
def bfs_keyed(problem, keyfn):
    start = problem.get_start_state()
    if problem.is_goal_state(start): return []
    parent = {start: None}; seen = {keyfn(start)}; q = deque([start])
    while q:
        s = q.popleft()
        for c, a, _ in problem.get_successors(s):
            k = keyfn(c)
            if k in seen: continue
            seen.add(k); parent[c] = (s, a)
            if problem.is_goal_state(c): return search._reconstruct(parent, c)
            q.append(c)
    return None
keys = {
  'full state (correct)': lambda s: s,
  '(x,y) only': lambda s: (s.x, s.y),
  '(x,y,t) no masks': lambda s: (s.x, s.y, s.t),
  '(x,y,pellets,fruits,t) no poison/discount': lambda s: (s.x, s.y, s.pellets, s.fruits, s.t),
}
print(f"{'map':<10}{'visited key':<44}{'result':<26}{'cost':>7}{'expanded':>10}")
for lv in LEVELS:
    if lv.key not in ('warmup', 'fruits', 'patrol', 'poison', 'discount', 'classic'): continue
    for name, kf in keys.items():
        world = World(lv); prob = PacmanSearchProblem(world, world.initial_state(), lv.node_limit)
        try: plan = bfs_keyed(prob, kf)
        except SearchLimitReached: print(f"{lv.key:<10}{name:<44}{'node limit':<26}"); continue
        if plan is None: res, cost = 'None (WRONG: a plan exists)' if lv.key != 'nosol' else 'None', ''
        else:
            ok, c, _ = validate_plan(lv, plan); res, cost = ('valid plan' if ok else 'INVALID plan'), f'{c:.1f}'
        print(f"{lv.key:<10}{name:<44}{res:<26}{cost:>7}{prob.expanded:>10}")
