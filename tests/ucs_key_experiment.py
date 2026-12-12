"""Analysis only: UCS with an incomplete visited/closed key (poison / discount fields dropped)."""
import sys, os, heapq; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS
from math import inf
def ucs_keyed(problem, keyfn):
    start = problem.get_start_state(); closed = set(); parent = {start: None}; best = {keyfn(start): 0.0}; c = 0
    heap = [(0.0, 0, start)]
    while heap:
        g, _, s = heapq.heappop(heap)
        k = keyfn(s)
        if k in closed: continue
        if problem.is_goal_state(s): return search._reconstruct(parent, s)
        closed.add(k)
        for ch, a, cost in problem.get_successors(s):
            ck = keyfn(ch)
            if ck in closed: continue
            if g + cost < best.get(ck, inf):
                best[ck] = g + cost; parent[ch] = (s, a); c += 1; heapq.heappush(heap, (g + cost, c, ch))
    return None
keys = {'full state (correct)': lambda s: s,
        'drop poison+discount fields': lambda s: (s.x, s.y, s.pellets, s.fruits, s.t),
        'drop poison only': lambda s: (s.x, s.y, s.pellets, s.fruits, s.t, s.discount_remaining, s.discount_collected),
        'drop discount fields only': lambda s: (s.x, s.y, s.pellets, s.fruits, s.t, s.poison)}
print(f"{'map':<10}{'closed-set key':<32}{'cost':>7}{'optimal':>9}  verdict")
for lv in LEVELS:
    if lv.key not in ('poison', 'discount', 'classic'): continue
    opt = run(lv, 'UCS').cost
    for name, kf in keys.items():
        world = World(lv); prob = PacmanSearchProblem(world, world.initial_state(), lv.node_limit)
        plan = ucs_keyed(prob, kf)
        if plan is None: print(f"{lv.key:<10}{name:<32}{'None':>7}{opt:>9}  WRONG"); continue
        ok, c, _ = validate_plan(lv, plan)
        print(f"{lv.key:<10}{name:<32}{c:>7.1f}{opt:>9.1f}  {'optimal' if abs(c-opt)<1e-9 else 'SUBOPTIMAL (+%.1f)' % (c-opt)}")
