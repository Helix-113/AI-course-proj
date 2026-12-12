# بخش‌های مهم کد (تولید خودکار از `source/search.py` — بدون ویرایش دستی)

شمارهٔ خطوط مربوط به فایل نهایی داخل این بسته است.


## ۱. بازسازی مسیر از Parent Map  (خطوط 82–92)

هر حالت فقط پیوند `(parent_state, action)` را نگه می‌دارد؛ مسیر کامل ذخیره نمی‌شود.

```python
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
```


## ۲. BFS  (خطوط 98–119)

FIFO با `deque`؛ `parent` هم نقش کشف‌شده را دارد؛ هدف هنگام تولید تست می‌شود؛ حالت کامل کلید است.

```python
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
```


## ۳. DFS  (خطوط 122–143)

Stack؛ Parent هنگام گسترش ثبت می‌شود؛ فرزندان معکوس push می‌شوند تا ترتیب موتور (R اول) حفظ شود.

```python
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
```


## ۴. UCS  (خطوط 149–173)

`best_g` + `closed` + حذف lazy ورودی‌های قدیمی؛ هدف هنگام pop؛ هزینه از `get_successors`.

```python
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
```


## ۵. A*  (خطوط 485–526)

`(f, h, counter)`؛ کش `h` به‌ازای حالت؛ حالت با `h=inf` هرگز push نمی‌شود؛ بدون Reopening (h سازگار).

```python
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
```


## ۶. Greedy  (خطوط 460–482)

فقط `h`؛ هر حالت یک بار push می‌شود.

```python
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
```


## ۷. تابع heuristic  (خطوط 430–454)

ورودی مستقل `(problem, state)`؛ سه حالت تخفیف؛ مدل استاتیک کش می‌شود.

```python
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
```


## ۸. کران پایین مسئلهٔ آرام‌شده (`_bound`)  (خطوط 333–381)

Held-Karp دقیق برای ≤۱۲ هدف؛ وگرنه `max(A,B,C)`.

```python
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
```


## ۹. Held-Karp (`_tour_from`)  (خطوط 280–301)

بازگشتی با memo؛ فاصله‌های جهت‌دار.

```python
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
```


## ۱۰. اثر تخفیف (`discounted`)  (خطوط 408–416)

`φ(u)=max(u/2, u − best_k/2)`.

```python
    def discounted(self, base_bound: float, start_pos: int, actions: int) -> float:
        """Lower bound on the real cost when the next `actions` actions (taken
        from `start_pos`) may be halved. A halved action saves half of its base
        cost, so the saving is at most half the base cost of those `actions`
        consecutive actions (<= walk_best) and at most half the whole base cost:
            cost >= max(u/2, u - walk_best[actions][start_pos]/2)."""
        if actions <= 0 or base_bound == inf:
            return base_bound
        return max(0.5 * base_bound, base_bound - 0.5 * self.walk_best[actions][start_pos])
```
