"""Custom maps (test only) where Wait is necessary; compares with/without W via a successor filter."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import Level, patrol, LEVELS
class NoWait:
    def __init__(self, p): self.p = p
    def get_successors(self, s): return [t for t in self.p.get_successors(s) if t[1] != 'W']
    def __getattr__(self, n): return getattr(self.p, n)
def solve(lv, name, nowait):
    world = World(lv); p = PacmanSearchProblem(world, world.initial_state(), lv.node_limit)
    if nowait: p = NoWait(p)
    plan = getattr(search, name)(p)
    if plan is None: return None
    ok, c, _ = validate_plan(lv, plan); return (c, len(plan), plan.count('W'), ''.join(plan), ok)
L = {l.key: l for l in LEVELS}
print('classic with W   : A*', solve(L['classic'], 'astar', False)[:3])
print('classic without W: A*', solve(L['classic'], 'astar', True)[:3])
print('patrol  with W   : A*', solve(L['patrol'], 'astar', False))
print('patrol  without W: A*', solve(L['patrol'], 'astar', True))
lay = ['#########', '####.####', '#S.....C#', '####.####', '#########']
for nm, off in (('shaft ghost offset 0', 0), ('shaft ghost offset 1', 1), ('shaft ghost offset 2', 2)):
    lv = Level(key='fw', title='', aspect='', hint='', layout=lay, ghost_paths=[patrol([(4,1),(4,2),(4,3)], off)], node_limit=100000)
    print(nm)
    for nw in (False, True):
        for name in ('ucs', 'astar'):
            print('   ', 'noW  ' if nw else 'withW', name, solve(lv, name, nw))
