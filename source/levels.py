"""
Level definitions. Each level isolates ONE idea so a failing test points at one bug.

Legend:  '#' wall   '.' floor   '~' slow zone (cost 5)   'P' warp portal (pairs cycle)
         'X' poison   'A' antidote   'D' one-time 50% movement discount   'H' ghost house (solid)
         'F' power pellet   'R' fruit   'C' exit   'S' start

Discount rule: D is optional; entering it activates a 50% discount on the next five actions,
including waits. The action entering D is not discounted. Poison surcharge is added after
the discount and is never discounted. The D item can only be collected once.
Fruits are numbered in reading order (top-to-bottom, left-to-right);
fruit_requirements[i] = pellets that must already be eaten for fruit i to count.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple

Vec = Tuple[int, int]


def patrol(segment: List[Vec], offset: int = 0) -> List[Vec]:
    """A ghost that walks back and forth along `segment` (cycle length 2*(n-1))."""
    cycle = segment + segment[-2:0:-1]
    return cycle[offset:] + cycle[:offset]


@dataclass
class Level:
    key: str
    title: str
    aspect: str  # shown in the GUI
    hint: str  # shown by the autograder when a student fails this level
    layout: List[str]
    ghost_paths: List[List[Vec]] = field(default_factory=list)
    fruit_requirements: List[int] = field(default_factory=list)
    node_limit: int = 100_000  # get_successors calls allowed before we stop the search
    heuristic_matters: bool = False  # autograder: A* must expand far fewer nodes than UCS


LEVELS: List[Level] = [
    Level(
        key="warmup",
        title="Warm-up",
        aspect="Tiny open maze, no ghosts. Plan format, goal test, basic search.",
        hint="Return a list of action letters like ['R','D'] and test is_goal_state on expansion.",
        layout=[
            "#########",
            "#S......#",
            "#.##.##.#",
            "#...F..C#",
            "#########",
        ],
        node_limit=20_000,
    ),
    Level(
        key="room",
        title="Open Room",
        aspect="Wide open room full of loops. Needs a visited set (graph search).",
        hint="Keep a visited/closed set of whole states so no state is expanded twice.",
        layout=[
            "#########",
            "#S......#",
            "#.......#",
            "#...F...#",
            "#.......#",
            "#......C#",
            "#########",
        ],
        node_limit=2_000,
    ),
    Level(
        key="costs",
        title="Slow Zones",
        aspect="The short way crosses slow tiles (cost 5). Fewest steps is not cheapest.",
        hint="BFS minimises steps, UCS/A* must minimise total cost: use the step_cost from get_successors.",
        layout=[
            "############",
            "#..........#",
            "#.########.#",
            "#SF.~~~~..C#",
            "############",
        ],
        node_limit=20_000,
    ),
    Level(
        key="heuristic",
        title="Heuristic Power",
        aspect="Big room with a slow lake. A* should expand far fewer nodes than UCS.",
        hint="A* priority is g + h. Greedy uses h only. UCS uses g only.",
        layout=[
            "###############",
            "#S............#",
            "#.............#",
            "#....~~~~~....#",
            "#....~~~~~....#",
            "#.F..~~~~~...C#",
            "#.............#",
            "#.............#",
            "###############",
        ],
        node_limit=100_000,
        heuristic_matters=True,
    ),
    Level(
        key="patrol",
        title="Hide in the Alcove",
        aspect="A ghost sweeps the corridor. Pac-Man must dodge into the alcove and wait.",
        hint="The state includes t. Never key your visited set on (x, y) alone.",
        layout=[
            "##############",
            "######.#######",
            "#S.........FC#",
            "##############",
        ],
        ghost_paths=[patrol([(x, 2) for x in range(2, 11)], 0)],
        node_limit=100_000,
    ),
    Level(
        key="fruits",
        title="Fruit Order",
        aspect="Fruits only count after enough pellets. Cells must be revisited later.",
        hint="Pellet/fruit masks are part of the state: same (x, y) with different masks is a different state.",
        layout=[
            "##############",
            "#S.R.F.R.F..C#",
            "#............#",
            "##############",
        ],
        fruit_requirements=[1, 2],
        node_limit=100_000,
    ),
    Level(
        key="poison",
        title="Poison Swamp",
        aspect="Poison tiles (X) make the next 5 actions cost +2. The antidote (A) cures. Pay, cure or detour?",
        hint="The poison counter is part of the state. A visited set that ignores it prunes the cheaper plans.",
        layout=[
            "################",
            "#S.F..XX......C#",
            "#.#######A####.#",
            "#.....~~.......#",
            "################",
        ],
        node_limit=100_000,
    ),
    Level(
        key="discount",
        title="Discount Effects",
        aspect="A one-time 50% discount lasts five actions, including waits. Poison is a separate surcharge.",
        hint="Track discount_remaining and discount_collected separately from poison. Waiting consumes a discount action.",
        layout=[
            "###########",
            "#S..X..D.C#",
            "#.#.###.###",
            "#F...A..R.#",
            "###########",
        ],
        fruit_requirements=[1],
        node_limit=100_000,
    ),
    Level(
        key="nosol",
        title="Impossible",
        aspect="The fruit needs 3 pellets but only 2 exist. Return None, do not loop.",
        hint="When the frontier runs empty, return None.",
        layout=[
            "###########",
            "#S.F.F.R.C#",
            "#.........#",
            "###########",
        ],
        fruit_requirements=[3],
        node_limit=100_000,
    ),
    Level(
        key="classic",
        title="Classic Maze",
        aspect="Everything at once: ghosts, portals, slow zones, poison, pellets, fruits.",
        hint="If the earlier levels pass, this one is about efficiency.",
        layout=[
            "#####################",
            "#..F......#........C#",
            "#.###.###.#.###.###.#",
            "#......X.....X.....F#",
            "#.###.#.#####.#.###.#",
            "#..R..#...R...#..R..#",
            "#####.#.HHHHH.#.#####",
            "P.....#.HHHHH.#.....P",
            "#####.#.HHHHH.#.#####",
            "#....A#.......#D....#",
            "#.###~#.#####.#.###.#",
            "#.F~~~..........~...#",
            "#.###.###.#.###.###.#",
            "#S........#......F..#",
            "#####################",
        ],
        ghost_paths=[
            patrol([(9, 9), (10, 9), (11, 9), (12, 9), (13, 9)], 0),
            patrol([(15, 4), (15, 5), (15, 6), (15, 7), (15, 8)], 2),
            patrol([(4, 11), (5, 11), (6, 11), (7, 11), (8, 11)], 0),
        ],
        fruit_requirements=[1, 2, 3],
        node_limit=400_000,
        heuristic_matters=True,
    ),
]


def level_by_key(key: str) -> int:
    for i, level in enumerate(LEVELS):
        if level.key == key:
            return i
    raise KeyError(f"unknown map {key!r}; choose from {[l.key for l in LEVELS]}")
