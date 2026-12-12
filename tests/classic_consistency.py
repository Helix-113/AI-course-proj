import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from harness import *
from levels import LEVELS, level_by_key
import heapq
lv = LEVELS[level_by_key('classic')]
world = World(lv); prob = PacmanSearchProblem(world, world.initial_state(), 10**9)
start = world.initial_state()
# explore exactly the region UCS explores (g < optimum 80.5) plus boundary edges
best={start:0.0}; heap=[(0.0,0,start)]; closed=set(); n=0; viol=0; edges=0; cnt=0; maxh=0
while heap:
    g,_,s=heapq.heappop(heap)
    if s in closed: continue
    if world.is_goal(s): break
    closed.add(s); h=search.heuristic(prob,s)
    for a,c,k in world.neighbors(s):
        hc=search.heuristic(prob,c); edges+=1
        if h > k+hc+1e-9: viol+=1
        if g+k < best.get(c,1e18):
            best[c]=g+k; cnt+=1; heapq.heappush(heap,(g+k,cnt,c))
print('classic: states checked',len(closed),'edges',edges,'consistency violations',viol,'h(start)=',search.heuristic(prob,start))
