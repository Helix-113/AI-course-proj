"""Analysis only: A* tie-breaking variants on the ten public maps (search.py is not modified)."""
import sys, os, heapq; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import LEVELS
from math import inf
def make_astar(tie):
    def astar(problem):
        start = problem.get_start_state(); h0 = search.heuristic(problem, start)
        best_g = {start: 0.0}; parent = {start: None}; hc = {start: h0}; closed = set(); cnt = 0
        key = lambda f, h, g, c: {'(f,h,counter)  [used]': (f, h, c), '(f,h,-counter)': (f, h, -c), '(f,-g,counter)': (f, -g, c),
                                   '(f,counter) FIFO': (f, c, 0), '(f,-counter) LIFO': (f, -c, 0)}[tie]
        heap = [(key(h0, h0, 0.0, 0), start)]
        while heap:
            _, s = heapq.heappop(heap)
            if s in closed: continue
            if problem.is_goal_state(s): return search._reconstruct(parent, s)
            closed.add(s); g = best_g[s]
            for ch, a, k in problem.get_successors(s):
                if ch in closed: continue
                ng = g + k
                if ng >= best_g.get(ch, inf): continue
                h = hc.get(ch)
                if h is None: h = search.heuristic(problem, ch); hc[ch] = h
                if h == inf: continue
                best_g[ch] = ng; parent[ch] = (s, a); cnt += 1
                heapq.heappush(heap, (key(ng + h, h, ng, cnt), ch))
        return None
    return astar
original = search.astar
print(f"{'tie-break key':<24}{'total expanded':>15}   per map {[l.key for l in LEVELS]}")
for tie in ['(f,h,counter)  [used]', '(f,h,-counter)', '(f,-g,counter)', '(f,counter) FIFO', '(f,-counter) LIFO']:
    search.astar = make_astar(tie); per = [run(lv, 'A*').expanded for lv in LEVELS]; search.astar = original
    print(f"{tie:<24}{sum(per):>15}   {per}")
