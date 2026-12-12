"""Independent test harness (does NOT modify the engine; uses only its public classes)."""
import heapq, math, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'source'))
import pacman
from pacman import World, PacmanSearchProblem, SearchLimitReached, ALGORITHMS
import search

def validate_plan(level, plan):
    """Replay `plan` through problem.get_successors only; return (ok, cost, msg)."""
    world = World(level)
    prob = PacmanSearchProblem(world, world.initial_state(), 10**9)
    s = prob.get_start_state(); cost = 0.0
    for i, a in enumerate(plan):
        nxt = [(c, k) for (c, act, k) in prob.get_successors(s) if act == a]
        if not nxt:
            return False, cost, f"illegal action {a} at step {i}"
        s, k = nxt[0]; cost += k
    if not prob.is_goal_state(s):
        return False, cost, "not goal at end"
    return True, cost, "ok"

def run(level, algo, node_limit=None):
    world = World(level)
    r = pacman.run_search(world, world.initial_state(), algo, search, node_limit)
    return r

def full_graph(level, cap=3_000_000):
    """Enumerate every reachable state with its edges (small maps only)."""
    world = World(level)
    start = world.initial_state()
    edges = {}
    stack = [start]; edges[start] = None
    while stack:
        s = stack.pop()
        out = [(c, a, k) for a, c, k in world.neighbors(s)]
        edges[s] = out
        for c, a, k in out:
            if c not in edges:
                edges[c] = None; stack.append(c)
        if len(edges) > cap: return world, None
    return world, edges

def check_heuristic_full(level):
    """Exact h* by reverse Dijkstra on the full graph; verify 0<=h<=h*, consistency, h(goal)=0."""
    world, edges = full_graph(level)
    if edges is None: return None
    prob = PacmanSearchProblem(world, world.initial_state(), 10**9)
    rev = {s: [] for s in edges}
    for s, out in edges.items():
        for c, a, k in out: rev[c].append((s, k))
    dist = {s: math.inf for s in edges}
    heap = []
    for s in edges:
        if world.is_goal(s): dist[s] = 0.0; heapq.heappush(heap, (0.0, id(s), s))
    while heap:
        d, _, s = heapq.heappop(heap)
        if d > dist[s]: continue
        for p, k in rev[s]:
            if d + k < dist[p]: dist[p] = d + k; heapq.heappush(heap, (dist[p], id(p), p))
    bad_adm = bad_con = bad_goal = bad_neg = 0; n = 0; tight = 0
    hc = {}
    for s in edges:
        hc[s] = search.heuristic(prob, s)
    for s, out in edges.items():
        h = hc[s]
        if h < 0: bad_neg += 1
        if world.is_goal(s) and h != 0: bad_goal += 1
        if h > dist[s] + 1e-9: bad_adm += 1
        if dist[s] < math.inf and abs(h - dist[s]) < 1e-9: tight += 1
        for c, a, k in out:
            n += 1
            if h > k + hc[c] + 1e-9: bad_con += 1
    return dict(states=len(edges), edges=n, neg=bad_neg, goal=bad_goal, admissible_viol=bad_adm,
                consistency_viol=bad_con, solvable=sum(1 for s in edges if dist[s] < math.inf),
                h_start=hc[world.initial_state()], opt_start=dist[world.initial_state()])
