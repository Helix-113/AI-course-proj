"""Analysis only: do portals shorten any static distance between important points of 'classic'?"""
import sys, os, heapq; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS
lv = [l for l in LEVELS if l.key == 'classic'][0]
world = World(lv); prob = PacmanSearchProblem(world, world.initial_state(), 10**6)
pos = prob.get_static_positions()
def dijkstra(src, drop_portals):
    dist = {src: 0.0}; pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]: continue
        for v, w in prob.get_static_successors(u):
            if drop_portals and abs(u[0]-v[0]) + abs(u[1]-v[1]) > 1: continue   # portal edge = teleport
            if d + w < dist.get(v, 1e18): dist[v] = d + w; heapq.heappush(pq, (d + w, v))
    return dist
pts = {'start': world.start, 'goal': prob.get_goal_position(), 'D': prob.get_discount_position()}
pts.update({f'pellet{i}': p for i, p in enumerate(prob.get_pellet_positions())})
pts.update({f'fruit{i}': p for i, p in enumerate(prob.get_fruit_positions())})
print('portal tiles:', world.warps)
changed = 0; total = 0
for a, pa in pts.items():
    da, db = dijkstra(pa, False), dijkstra(pa, True)
    for b, pb in pts.items():
        if a == b: continue
        total += 1
        if db.get(pb, 1e18) != da[pb]:
            changed += 1; print(f'  d({a}->{b}): with portals {da[pb]}  without portals {db.get(pb)}')
print(f'pairs whose static distance is shortened by portals: {changed} of {total}')
