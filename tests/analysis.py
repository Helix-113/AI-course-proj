"""Collects the real measurements needed by the report's analytical questions."""
import sys, heapq, copy; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from harness import *
from levels import LEVELS, level_by_key, Level
from math import inf
import pacman
L = {l.key: l for l in LEVELS}

def render(level, plan):
    """ASCII rendering of the path (TEXT, not a game screenshot)."""
    world = World(level); s = world.initial_state(); grid = [list(r) for r in level.layout]
    order = {}
    for i, a in enumerate(plan):
        s2, _ = world.step(s, a); 
        if (s2.x, s2.y) != (s.x, s.y) and grid[s2.y][s2.x] in '.':
            grid[s2.y][s2.x] = {'U':'^','D':'v','L':'<','R':'>'}.get(a, '*')
        s = s2
    return '\n'.join(''.join(r) for r in grid)

print("=== 1. patrol: use of W per algorithm ===")
for a in ALGORITHMS:
    r = run(L['patrol'], a)
    print(f"{a:<7} plan={''.join(r.actions)}  W={r.actions.count('W')}  cost={r.cost}  expanded={r.expanded}")

class NoWait:
    """Wrapper problem that removes the Wait action (analysis only)."""
    def __init__(self, p): self.p = p
    def get_successors(self, s): return [t for t in self.p.get_successors(s) if t[1] != 'W']
    def __getattr__(self, n): return getattr(self.p, n)
print("\n=== 1b. patrol without W (wrapper filters W; engine untouched) ===")
for name in ['bfs','dfs','ucs','greedy','astar']:
    world = World(L['patrol']); prob = NoWait(PacmanSearchProblem(world, world.initial_state(), 10**6))
    plan = getattr(search, name)(prob)
    print(f"{name:<7}", 'None (no plan)' if plan is None else ''.join(plan))

print("\n=== 2. costs: BFS vs UCS ===")
for a in ['BFS','UCS','A*']:
    r = run(L['costs'], a); print(f"{a:<4} steps={len(r.actions)} cost={r.cost} expanded={r.expanded} plan={''.join(r.actions)}")
print(render(L['costs'], run(L['costs'],'BFS').actions)); print(); print(render(L['costs'], run(L['costs'],'UCS').actions))

print("\n=== 3. discount map: does optimal plan take D? ===")
lv = L['discount']
for a in ['UCS','A*','Greedy','BFS']:
    r = run(lv, a)
    world = World(lv); visitedD = any(s.discount_collected for s in r.states)
    print(f"{a:<6} cost={r.cost} steps={len(r.actions)} takes_D={visitedD} plan={''.join(r.actions)}")
nod = Level(key='discount_noD', title='', aspect='', hint='', layout=[row.replace('D','.') for row in lv.layout],
            fruit_requirements=lv.fruit_requirements, node_limit=100000)
r0 = run(nod, 'UCS'); print(f"same map with D tile replaced by floor: UCS cost={r0.cost} plan={''.join(r0.actions)}")
lvc = L['classic']; rc = run(lvc,'A*')
print('classic A* takes D:', any(s.discount_collected for s in rc.states), ' cost', rc.cost)
nodc = Level(key='classic_noD', title='', aspect='', hint='', layout=[row.replace('D','.') for row in lvc.layout],
             ghost_paths=lvc.ghost_paths, fruit_requirements=lvc.fruit_requirements, node_limit=400000)
r1 = run(nodc,'A*'); print(f"classic with D replaced by floor: A* cost={r1.cost}")

print("\n=== 4. portals in classic: portal entries used in the plans ===")
world = World(lvc)
for a in ['UCS','A*','Greedy','BFS','DFS']:
    r = run(lvc, a); jumps = sum(1 for s0, s1 in zip(r.states, r.states[1:]) if abs(s0.x-s1.x)+abs(s0.y-s1.y) > 1)
    print(f"{a:<6} portal uses={jumps} steps={len(r.actions)} cost={r.cost} W={r.actions.count('W')} poison_steps={sum(1 for s in r.states if s.poison>0)}")
print('A* plan:', ''.join(run(lvc,'A*').actions))

print("\n=== 5. weighted A* (h*alpha), analysis only ===")
def wastar(problem, alpha):
    start=problem.get_start_state(); h0=alpha*search.heuristic(problem,start)
    best_g={start:0.0}; parent={start:None}; closed=set(); cnt=0; heap=[(h0,h0,0,start)]; exp=0
    while heap:
        _,_,_,s=heapq.heappop(heap)
        if s in closed: continue
        if problem.is_goal_state(s): return search._reconstruct(parent,s)
        closed.add(s); g=best_g[s]
        for ch,a,k in problem.get_successors(s):
            if ch in closed: continue
            ng=g+k
            if ng>=best_g.get(ch,inf): continue
            h=alpha*search.heuristic(problem,ch)
            best_g[ch]=ng; parent[ch]=(s,a); cnt+=1; heapq.heappush(heap,(ng+h,h,cnt,ch))
for key in ['heuristic','classic','patrol','poison']:
    lv=L[key]
    for alpha in [1.0,1.5,2.0,3.0,5.0]:
        world=World(lv); prob=PacmanSearchProblem(world,world.initial_state(),lv.node_limit)
        try: plan=wastar(prob,alpha)
        except SearchLimitReached: plan='LIMIT'
        if plan in (None,'LIMIT'): print(key,alpha,plan); continue
        ok,c,_=validate_plan(lv,plan); print(f"{key:<10} alpha={alpha:<4} expanded={prob.expanded:<7} cost={c}")

print("\n=== 6. tie-breaking: UCS FIFO vs LIFO (analysis only) ===")
def ucs_tie(problem, lifo):
    start=problem.get_start_state(); best={start:0.0}; parent={start:None}; closed=set(); c=0; heap=[(0.0,0,start)]
    while heap:
        g,_,s=heapq.heappop(heap)
        if s in closed: continue
        if problem.is_goal_state(s): return search._reconstruct(parent,s)
        closed.add(s)
        for ch,a,k in problem.get_successors(s):
            if ch in closed: continue
            if g+k<best.get(ch,inf): best[ch]=g+k; parent[ch]=(s,a); c+=1; heapq.heappush(heap,(g+k,-c if lifo else c,ch))
for key in ['warmup','room','heuristic','fruits','poison','patrol','discount']:
    out=[]
    for lifo in (False,True):
        world=World(L[key]); prob=PacmanSearchProblem(world,world.initial_state(),10**6); plan=ucs_tie(prob,lifo)
        out.append((''.join(plan), prob.expanded))
    print(f"{key:<10} FIFO exp={out[0][1]:<5} LIFO exp={out[1][1]:<5} same_plan={out[0][0]==out[1][0]}")
    if out[0][0]!=out[1][0]: print('   FIFO:',out[0][0],'\n   LIFO:',out[1][0])

print("\n=== 7. state-space size bound per map: cells x 2^p x 2^f x period x 6 x 6 x 2 ===")
import math
for lv in LEVELS:
    w=World(lv); cells=len(w.static_positions()); p=len(w.pellets); f=len(w.fruits)
    per=w.period; d=1 if w.discount_pos else 0
    bound=cells*2**p*2**f*per*6*(6 if d else 1)*(2 if d else 1)
    print(f"{lv.key:<10} cells={cells:<4} pellets={p} fruits={f} period={per:<3} discount={bool(d)} grid_bound={w.w*w.h:<4} upper_bound_states={bound}")
