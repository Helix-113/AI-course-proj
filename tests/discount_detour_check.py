"""Analysis only: does A* detour to collect the discount tile? Compare plans with and without the D tile."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS, Level
for key, nodes in (('discount', 100000), ('classic', 400000)):
    lv = [l for l in LEVELS if l.key == key][0]
    nod = Level(key=key + '_noD', title='', aspect='', hint='', layout=[r.replace('D', '.') for r in lv.layout], ghost_paths=lv.ghost_paths,
                fruit_requirements=lv.fruit_requirements, node_limit=nodes)
    w = World(lv); dpos = w.discount_pos
    a, b = run(lv, 'A*'), run(nod, 'A*')
    idx = next((i for i, s in enumerate(a.states) if s.discount_collected), None)
    print(f"== {key}: D tile at {dpos}")
    print(f"  A* with D   : cost {a.cost}, steps {len(a.actions)}, D collected at step {idx} (of {len(a.actions)}), plan {''.join(a.actions)}")
    print(f"  A* without D: cost {b.cost}, steps {len(b.actions)}, plan {''.join(b.actions)}")
    print(f"  same sequence of cells? {[s.pos for s in a.states] == [s.pos for s in b.states]}   same action string? {a.actions == b.actions}")
    print(f"  saving from D: {b.cost - a.cost}")
    # extra steps with D beyond the no-D plan
    print(f"  extra steps with D vs without: {len(a.actions) - len(b.actions)}")
    # how many of the 5 discounted actions were actually used before goal
    used = sum(1 for s0, s1 in zip(a.states, a.states[1:]) if s0.discount_remaining > 0)
    print(f"  discounted actions actually taken: {used} of 5")
