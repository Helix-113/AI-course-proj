"""Edge cases: start==goal, node-limit propagation, determinism."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS
import search
class StartIsGoal:
    def __init__(self, p, s): self.p, self.s = p, s
    def get_start_state(self): return self.s
    def is_goal_state(self, st): return self.p.is_goal_state(st)
    def get_successors(self, st): return self.p.get_successors(st)
    def __getattr__(self, n): return getattr(self.p, n)
lv = LEVELS[0]; w = World(lv)
sample = w.initial_state()
goal_state = type(sample)(w.goal[0], w.goal[1], w.all_pellets_mask, w.all_fruits_mask, 0, 0, 0, False)
assert w.is_goal(goal_state)
for name in ('bfs', 'dfs', 'ucs', 'greedy', 'astar'):
    p = StartIsGoal(PacmanSearchProblem(w, goal_state, 10**6), goal_state)
    print(f'start==goal  {name:<7} ->', getattr(search, name)(p), ' expanded =', p.p.expanded)
print('heuristic(goal) =', search.heuristic(PacmanSearchProblem(w, goal_state, 10**6), goal_state))
w2 = World(LEVELS[-1])
for name in ('bfs', 'dfs', 'ucs', 'astar'):
    p2 = PacmanSearchProblem(w2, w2.initial_state(), 50)
    try: getattr(search, name)(p2); print(name, 'returned without hitting the limit?!')
    except SearchLimitReached: print(f'node limit propagates cleanly from {name}')
for lv in LEVELS:
    a = run(lv, 'A*').actions; b = run(lv, 'A*').actions; d1 = run(lv, 'DFS').actions; d2 = run(lv, 'DFS').actions
    assert a == b and d1 == d2, lv.key
print('determinism: A* and DFS plans identical across repeated runs on all 10 maps')
