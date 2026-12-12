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
from typing import List, Optional

Plan = Optional[List[str]]


def bfs(problem) -> Plan:
    """Breadth-first search: expand the shallowest node first."""
    # TODO: implement
    raise NotImplementedError("bfs")


def dfs(problem) -> Plan:
    """Depth-first search: expand the deepest node first."""
    # TODO: implement
    raise NotImplementedError("dfs")


def ucs(problem) -> Plan:
    """Uniform-cost search: expand the node with the lowest path cost g(n)."""
    # TODO: implement
    raise NotImplementedError("ucs")


def heuristic(problem, state) -> float:
    """Return your own estimate of the remaining cost from state to the goal."""
    # TODO: design and implement your heuristic using the public map queries above.
    raise NotImplementedError("heuristic")


def greedy(problem) -> Plan:
    """Greedy best-first search: expand the node with the lowest h(n)."""
    # TODO: implement; use heuristic(problem, state) for priorities.
    raise NotImplementedError("greedy")


def astar(problem) -> Plan:
    """A* search: expand the node with the lowest f(n) = g(n) + h(n)."""
    # TODO: implement; use heuristic(problem, state) for priorities.
    raise NotImplementedError("astar")
