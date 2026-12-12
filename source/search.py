"""
CS188 Project: Pac-Man Search  --  STUDENT FILE
================================================
Implement the five search algorithms below. This is the ONLY file you edit.

Run the game:      python pacman.py          ([ and ] switch maps)
Headless check:    python pacman.py --check
TA grading:        autograder.py is kept in the TA package and is not distributed.

Goal of the maze: Pac-Man must eat ALL power pellets, eat ALL fruits
(each fruit only counts once Pac-Man has eaten at least N pellets, N = number on
the fruit), and finish on the exit tile -- while ghosts patrol on a repeating
schedule. The time step is part of the state, so waiting ("W") is a legal action.
Poison tiles (X) poison Pac-Man for a few actions: every poisoned action costs extra,
and the antidote (A) cures. The poison counter is part of the state. A one-time
optional discount tile (D) halves the next five actions after collection, including waits.
The action entering D is not discounted. Poison surcharge is added after the discount
and is not discounted.

The `problem` object provides these methods:

    problem.get_start_state()            -> start state
    problem.is_goal_state(state)         -> bool
    problem.get_successors(state)        -> list of (next_state, action, step_cost)
    problem.get_goal_position()          -> (x, y) exit position
    problem.get_pellet_positions()       -> tuple of pellet positions, in bitmask order
    problem.get_fruit_positions()        -> tuple of fruit positions, in bitmask order
    problem.get_discount_position()     -> discount tile (x, y), or None
    problem.get_static_positions()       -> tuple of traversable (x, y) positions
    problem.get_static_successors(pos)   -> list of (next_pos, step_cost)

A search state has fields `x`, `y`, `pos`, `pellets`, `fruits`, `t`, `poison`,
`discount_remaining`, and `discount_collected`. `pellets` and `fruits` are
bitmasks: bit i is 1 when item i has been collected. `discount_remaining` is
the number of discounted actions left (0..5), including waits; `discount_collected`
prevents collecting D more than once. Both discount fields and `poison` must
be considered when treating states as distinct.

The static-map methods ignore ghosts, waiting, and poison. They include walls,
portals, and UNDISCOUNTED base movement costs. A heuristic must account for
the temporary discount (or use an optimistic lower bound). The discount applies
to the base cost of movement and waiting (including terrain and portal surcharge),
but not to the poison penalty.
Use the public map information to design your OWN heuristic. There is deliberately
no built-in problem.heuristic().

You must implement `heuristic(problem, state)` below and call it from BOTH
`greedy()` and `astar()`. For A* to guarantee an optimal solution with graph
search, your heuristic should be admissible and consistent. The autograder
checks that your function is actually used; it does not provide a heuristic.

Rules
-----
* Return a list of actions, e.g. ["R", "R", "U", "W", "D"], that leads from the start
  state to a goal state. Return [] if the start is already a goal, and None if no
  plan exists.
* States are hashable (use them in sets / dict keys) but NOT orderable. If you put
  them in a heap, add a tie-breaker counter:  heapq.heappush(h, (priority, count, state))
* Call get_successors() once per expanded node -- the game counts these calls and
  shows them as "Expanded".
* Graph search: never expand the same state twice.
"""

from __future__ import annotations

import heapq
from collections import deque
from math import inf
from typing import Dict, List, Optional, Tuple

Plan = Optional[List[str]]

# Documented game constant (task statement / levels.py): a collected discount
# item halves the base cost of the next five actions.
_DISCOUNT_STEPS = 5
_WAIT_COST = 1.0  # documented base cost of a Wait action


# =============================================================================
# Shared helpers
# =============================================================================
def _reconstruct(parent: Dict, state) -> List[str]:
    """Rebuild the action list by walking parent links back to the start."""
    actions: List[str] = []
    while True:
        link = parent[state]
        if link is None:
            break
        state, action = link
        actions.append(action)
    actions.reverse()
    return actions


# =============================================================================
# Uninformed search
# =============================================================================
def bfs(problem) -> Plan:
    """Breadth-first search (FIFO queue, graph search on the full SearchState).

    The goal test is applied when a child is generated; for BFS this still
    returns a minimum-number-of-actions plan but avoids expanding a whole layer.
    """
    start = problem.get_start_state()
    if problem.is_goal_state(start):
        return []

    parent: Dict = {start: None}  # doubles as the "discovered" set
    frontier = deque([start])
    while frontier:
        state = frontier.popleft()
        for child, action, _cost in problem.get_successors(state):
            if child in parent:
                continue
            parent[child] = (state, action)
            if problem.is_goal_state(child):
                return _reconstruct(parent, child)
            frontier.append(child)
    return None


def dfs(problem) -> Plan:
    """Depth-first search (LIFO stack, closed set on the full SearchState).

    A stack entry carries (state, parent, action); the parent link is recorded
    only when the state is actually expanded, so the path is always consistent.
    Successors are pushed in reverse so the engine's order (R,U,D,L,W) is the
    order of exploration, which keeps the search deterministic.
    """
    start = problem.get_start_state()
    parent: Dict = {}
    stack: List[Tuple] = [(start, None, None)]
    while stack:
        state, prev, action = stack.pop()
        if state in parent:  # already expanded -> never expand twice
            continue
        parent[state] = None if prev is None else (prev, action)
        if problem.is_goal_state(state):
            return _reconstruct(parent, state)
        for child, act, _cost in reversed(problem.get_successors(state)):
            if child not in parent:
                stack.append((child, state, act))
    return None


# =============================================================================
# Cost-based search
# =============================================================================
def ucs(problem) -> Plan:
    """Uniform-cost search ordered by g(n), with lazy deletion in the heap."""
    start = problem.get_start_state()
    best_g: Dict = {start: 0.0}
    parent: Dict = {start: None}
    closed = set()
    counter = 0
    heap: List[Tuple] = [(0.0, counter, start)]
    while heap:
        g, _, state = heapq.heappop(heap)
        if state in closed:  # stale entry (a cheaper one was expanded earlier)
            continue
        if problem.is_goal_state(state):
            return _reconstruct(parent, state)
        closed.add(state)
        for child, action, cost in problem.get_successors(state):
            if child in closed:
                continue
            new_g = g + cost
            if new_g < best_g.get(child, inf):
                best_g[child] = new_g
                parent[child] = (state, action)
                counter += 1
                heapq.heappush(heap, (new_g, counter, child))
    return None


# =============================================================================
# Heuristic
# =============================================================================
_EXACT_TOUR_LIMIT = 12  # use the exact tour (Held-Karp) when at most this many targets remain


class _HeuristicModel:
    """Static, per-problem precomputation used by `heuristic`.

    Everything is derived from the public map queries only (no hard-coded maps).
    Static edges already contain portals, slow tiles, fruit-entry cost and the
    portal surcharge, so every distance below is an exact UNDISCOUNTED base cost
    on the relaxed problem "no ghosts, no waiting, no poison, fruits need no
    pellets first".

    Kept tables:
      * dist_to[t][p]  = directed shortest distance p -> terminal t;
      * to_goal[t]     = directed shortest distance terminal t -> exit;
      * dist_sym[t][p] = symmetric METRIC (shortest path on the undirected graph
                         with edge weight min(w(a->b), w(b->a))), used by the MST
                         fallback because a metric satisfies the triangle inequality;
      * walk_best[k][p]= largest base cost of k consecutive actions starting at p
                         (waiting allowed), used to bound what a discount can save.
    """

    def __init__(self, problem) -> None:
        positions = list(problem.get_static_positions())
        self.index = {pos: i for i, pos in enumerate(positions)}
        n = len(positions)
        forward: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
        backward: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
        undirected: List[Dict[int, float]] = [{} for _ in range(n)]
        for i, pos in enumerate(positions):
            for dest, cost in problem.get_static_successors(pos):
                j = self.index[dest]
                forward[i].append((j, cost))
                backward[j].append((i, cost))
                for a, b in ((i, j), (j, i)):
                    if cost < undirected[a].get(b, inf):
                        undirected[a][b] = cost
        sym_adj = [list(d.items()) for d in undirected]

        # walk_best[k][p]: max base cost of k consecutive actions from p (moves or waits)
        self.walk_best = [[0.0] * n]
        for _ in range(_DISCOUNT_STEPS):
            prev = self.walk_best[-1]
            self.walk_best.append(
                [max([_WAIT_COST + prev[i]] + [w + prev[j] for j, w in forward[i]]) for i in range(n)]
            )

        pellets = problem.get_pellet_positions()
        fruits = problem.get_fruit_positions()
        goal = problem.get_goal_position()
        discount = problem.get_discount_position()
        self.n_pellets = len(pellets)
        self.n_fruits = len(fruits)
        self.all_pellets = (1 << self.n_pellets) - 1
        self.all_fruits = (1 << self.n_fruits) - 1
        self.goal_index = self.index[goal]
        self.has_discount = discount is not None
        self.discount_index = self.index[discount] if self.has_discount else -1

        # One terminal id per distinct terminal position.
        terminal_of: Dict = {}
        self.terminal_pos: List[int] = []

        def terminal(pos) -> int:
            if pos not in terminal_of:
                terminal_of[pos] = len(self.terminal_pos)
                self.terminal_pos.append(self.index[pos])
            return terminal_of[pos]

        self.pellet_tid = [terminal(p) for p in pellets]
        self.fruit_tid = [terminal(p) for p in fruits]
        self.goal_tid = terminal(goal)
        self.discount_tid = terminal(discount) if self.has_discount else -1

        self.dist_to = [self._dijkstra(backward, src) for src in self.terminal_pos]
        goal_pos = self.terminal_pos[self.goal_tid]
        self.to_goal = [self._dijkstra(forward, src)[goal_pos] for src in self.terminal_pos]
        self.dist_sym = [self._dijkstra(sym_adj, src) for src in self.terminal_pos]

        self._cache_plain: Dict = {}
        self._cache_disc: Dict = {}
        self._cache_mst: Dict = {}
        self._tour: Dict = {}

    @staticmethod
    def _dijkstra(adjacency, source: int) -> List[float]:
        dist = [inf] * len(adjacency)
        dist[source] = 0.0
        heap = [(0.0, source)]
        while heap:
            d, u = heapq.heappop(heap)
            if d > dist[u]:
                continue
            for v, w in adjacency[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
        return dist

    # ------------------------------------------------------------------ bounds
    def _tour_from(self, t: int, left: int) -> float:
        """Held-Karp: cheapest directed walk that starts on terminal `t`, visits
        every terminal whose bit is set in `left`, and finishes on the exit."""
        if left == 0:
            return self.to_goal[t]
        key = (t, left)
        value = self._tour.get(key)
        if value is None:
            value = inf
            src = self.terminal_pos[t]
            rest = left
            while rest:
                low = rest & -rest
                u = low.bit_length() - 1
                rest ^= low
                leg = self.dist_to[u][src]
                if leg < value:
                    candidate = leg + self._tour_from(u, left ^ low)
                    if candidate < value:
                        value = candidate
            self._tour[key] = value
        return value

    def _mst(self, nodes: Tuple[int, ...]) -> float:
        """Weight of the minimum spanning tree of terminals `nodes` under dist_sym (Prim)."""
        cached = self._cache_mst.get(nodes)
        if cached is not None:
            return cached
        count = len(nodes)
        pos_of = self.terminal_pos
        key = [inf] * count
        key[0] = 0.0
        done = [False] * count
        total = 0.0
        for _ in range(count):
            u, u_key = -1, inf
            for i in range(count):
                if not done[i] and key[i] < u_key:
                    u, u_key = i, key[i]
            if u < 0:
                total = inf
                break
            done[u] = True
            total += u_key
            row = self.dist_sym[nodes[u]]
            for i in range(count):
                if not done[i]:
                    w = row[pos_of[nodes[i]]]
                    if w < key[i]:
                        key[i] = w
        self._cache_mst[nodes] = total
        return total

    def _bound(self, pos: int, remaining: List[int]) -> float:
        """Lower bound on the undiscounted base cost of any walk that starts at
        `pos`, visits every terminal in `remaining`, and ends on the exit.

        * Few targets left: the EXACT optimum of the relaxed problem (Held-Karp).
          It is the optimal-cost-to-go of a relaxation whose edges are the real
          edges, so it is admissible and consistent by construction.
        * Many targets left: max of three admissible and consistent estimates
          (Z = remaining terminals + exit):
            A. directed shortest distance pos -> exit;
            B. for each remaining target t:  d(pos,t) + d(t,exit);
            C. MST(Z) + min_{z in Z} D(pos,z). The first visits of the terminals
               form a Hamiltonian path of {pos} + Z whose start `pos` is a leaf:
               deleting it leaves a spanning tree of Z (weight >= MST(Z)) and the
               leaf edge weighs at least min_z D(pos,z).
        """
        dist_to = self.dist_to
        goal = self.goal_tid
        if len(remaining) <= _EXACT_TOUR_LIMIT:
            left = 0
            for t in remaining:
                left |= 1 << t
            best = inf
            rest = left
            while rest:
                low = rest & -rest
                u = low.bit_length() - 1
                rest ^= low
                leg = dist_to[u][pos]
                if leg < best:
                    candidate = leg + self._tour_from(u, left ^ low)
                    if candidate < best:
                        best = candidate
            if left == 0:
                best = dist_to[goal][pos]
            return best

        best = dist_to[goal][pos]  # A
        if best == inf:
            return inf
        for t in remaining:  # B
            leg = dist_to[t][pos] + self.to_goal[t]
            if leg == inf:
                return inf
            if leg > best:
                best = leg
        nodes = tuple(sorted(set(remaining) | {goal}))  # C
        c_bound = self._mst(nodes) + min(self.dist_sym[z][pos] for z in nodes)
        return c_bound if c_bound > best else best

    def _remaining(self, pellets: int, fruits: int) -> List[int]:
        rem = [tid for i, tid in enumerate(self.pellet_tid) if not (pellets >> i) & 1]
        rem += [tid for i, tid in enumerate(self.fruit_tid) if not (fruits >> i) & 1]
        return rem

    def plain(self, pos: int, pellets: int, fruits: int) -> float:
        key = (pos, pellets, fruits)
        value = self._cache_plain.get(key)
        if value is None:
            value = self._bound(pos, self._remaining(pellets, fruits))
            self._cache_plain[key] = value
        return value

    def with_discount_visit(self, pos: int, pellets: int, fruits: int) -> float:
        """Same bound, but the walk is also forced to visit the discount tile."""
        key = (pos, pellets, fruits)
        value = self._cache_disc.get(key)
        if value is None:
            rem = self._remaining(pellets, fruits)
            if self.discount_tid not in rem:
                rem.append(self.discount_tid)
            value = self._bound(pos, rem)
            self._cache_disc[key] = value
        return value

    def discounted(self, base_bound: float, start_pos: int, actions: int) -> float:
        """Lower bound on the real cost when the next `actions` actions (taken
        from `start_pos`) may be halved. A halved action saves half of its base
        cost, so the saving is at most half the base cost of those `actions`
        consecutive actions (<= walk_best) and at most half the whole base cost:
            cost >= max(u/2, u - walk_best[actions][start_pos]/2)."""
        if actions <= 0 or base_bound == inf:
            return base_bound
        return max(0.5 * base_bound, base_bound - 0.5 * self.walk_best[actions][start_pos])


def _get_model(problem) -> _HeuristicModel:
    model = getattr(problem, "_heuristic_model", None)
    if model is None:
        model = _HeuristicModel(problem)
        try:
            problem._heuristic_model = model
        except Exception:  # problem objects that refuse new attributes
            pass
    return model


def heuristic(problem, state) -> float:
    """Admissible and consistent estimate of the remaining cost (see report).

    h = discount-adjusted lower bound on the base cost still needed to eat all
    remaining pellets and fruits and reach the exit. Ghosts, waiting and the
    poison surcharge are ignored (they can only add cost); the discount is
    handled by an optimistic bound, so h never overestimates.
    """
    model = _get_model(problem)
    if state.pellets == model.all_pellets and state.fruits == model.all_fruits and model.index[state.pos] == model.goal_index:
        return 0.0

    pos = model.index[state.pos]
    base = model.plain(pos, state.pellets, state.fruits)
    if base == inf:
        return inf
    if state.discount_collected:
        return model.discounted(base, pos, state.discount_remaining)
    if not model.has_discount:
        return base
    # Discount tile not yet taken: either the plan never takes it (full price)
    # or it visits it first and then at most five actions (starting on that
    # tile) are halved.
    via_discount = model.with_discount_visit(pos, state.pellets, state.fruits)
    return min(base, model.discounted(via_discount, model.discount_index, _DISCOUNT_STEPS))


# =============================================================================
# Informed search
# =============================================================================
def greedy(problem) -> Plan:
    """Greedy best-first search: priority = h(n) only (ties -> oldest first)."""
    start = problem.get_start_state()
    h_start = heuristic(problem, start)
    if h_start == inf:
        return None
    parent: Dict = {start: None}  # discovered set; each state is pushed once
    counter = 0
    heap: List[Tuple] = [(h_start, counter, start)]
    while heap:
        _, _, state = heapq.heappop(heap)
        if problem.is_goal_state(state):
            return _reconstruct(parent, state)
        for child, action, _cost in problem.get_successors(state):
            if child in parent:
                continue
            parent[child] = (state, action)
            h = heuristic(problem, child)
            if h == inf:  # provably dead state
                continue
            counter += 1
            heapq.heappush(heap, (h, counter, child))
    return None


def astar(problem) -> Plan:
    """A* search: priority f(n) = g(n) + h(n), ties -> smaller h, then oldest.

    The heuristic is consistent, so the first time a state is popped its g is
    optimal and it is never reopened (reopening would also contradict the
    "never expand a state twice" rule). Stale heap entries are skipped.
    """
    start = problem.get_start_state()
    h_start = heuristic(problem, start)
    if h_start == inf:
        return None
    best_g: Dict = {start: 0.0}
    parent: Dict = {start: None}
    h_cache: Dict = {start: h_start}
    closed = set()
    counter = 0
    heap: List[Tuple] = [(h_start, h_start, counter, start)]
    while heap:
        _, _, _, state = heapq.heappop(heap)
        if state in closed:
            continue
        if problem.is_goal_state(state):
            return _reconstruct(parent, state)
        closed.add(state)
        g = best_g[state]
        for child, action, cost in problem.get_successors(state):
            if child in closed:
                continue
            new_g = g + cost
            if new_g >= best_g.get(child, inf):
                continue
            h = h_cache.get(child)
            if h is None:
                h = heuristic(problem, child)
                h_cache[child] = h
            if h == inf:
                continue
            best_g[child] = new_g
            parent[child] = (state, action)
            counter += 1
            heapq.heappush(heap, (new_g + h, h, counter, child))
    return None
