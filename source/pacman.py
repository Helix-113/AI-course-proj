"""
CS188 Project: Pac-Man Search  --  PROVIDED FILE (students do not edit)

    python pacman.py                  run the game with your search.py
    python pacman.py --map costs      start on a given map (see levels.py)
    python pacman.py --solution       use the TA solution (search_solution.py)
    python pacman.py --check          headless: all algorithms on all maps
Keys: [ and ] switch map, 1-5 run an algorithm, R reset, arrows/WASD + Space play by hand.
"""

from __future__ import annotations

import argparse
import importlib
import math
import time
from collections import deque
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple

import pygame

from levels import LEVELS, Level, level_by_key

Vec = Tuple[int, int]

# ----------------------------------------------------------------------------
# Layout constants
# ----------------------------------------------------------------------------
AREA_X, AREA_Y, AREA_W, AREA_H = 30, 84, 840, 600  # board area; each map is fitted + centred
PANEL_X = AREA_X + AREA_W + 30
WIDTH = PANEL_X + 370
HEIGHT = 720
FPS = 60
BUTTON_W = 140
BUTTON_H = 40

FLOOR_COST = 1.0
SLOW_COST = 5.0
FRUIT_COST = 2.0
WAIT_COST = 1.0
WARP_EXTRA = 0.5
POISON_STEPS = 5  # poisoned for this many actions after stepping on a poison tile
POISON_EXTRA = 2.0  # extra cost of every action taken while poisoned
DISCOUNT_STEPS = 5  # number of subsequent actions (moves or waits) discounted
DISCOUNT_FACTOR = 0.5  # discounted base action costs are halved

DIRS: Dict[str, Vec] = {"U": (0, -1), "D": (0, 1), "L": (-1, 0), "R": (1, 0), "W": (0, 0)}
ALGORITHMS = {"BFS": "bfs", "DFS": "dfs", "UCS": "ucs", "Greedy": "greedy", "A*": "astar"}

# Colours
BLACK = (0, 0, 0)
WALL_FILL = (6, 8, 30)
WALL_EDGE = (46, 80, 255)
YELLOW = (255, 221, 0)
DOT = (255, 214, 170)
CYAN = (90, 240, 255)
GHOST_COLORS = [(255, 40, 40), (255, 150, 220), (40, 220, 240)]
UI_TEXT = (226, 239, 247)
UI_DIM = (160, 184, 198)


# ----------------------------------------------------------------------------
# Search data structures
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class SearchState:
    x: int
    y: int
    pellets: int  # bitmask of eaten power pellets
    fruits: int  # bitmask of eaten fruits
    t: int  # time phase (ghost schedule)
    poison: int = 0  # poisoned actions left (0 = healthy)
    discount_remaining: int = 0  # discounted actions (moves or waits) left (0 = inactive)
    discount_collected: bool = False  # the one-time discount item was collected

    @property
    def pos(self) -> Vec:
        return self.x, self.y


@dataclass
class SearchResult:
    algorithm: str
    found: bool
    states: List[SearchState]
    actions: List[str]
    cost: float
    expanded: int
    elapsed_ms: float
    message: str
    repeated: int = 0  # states expanded more than once (graph-search bug)


class SearchLimitReached(Exception):
    pass


# ----------------------------------------------------------------------------
# World: game rules
# ----------------------------------------------------------------------------
def manhattan(a: Vec, b: Vec) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class World:
    def __init__(self, level: Level) -> None:
        self.level = level
        self.layout = level.layout
        self.h = len(self.layout)
        self.w = len(self.layout[0])
        assert all(len(r) == self.w for r in self.layout), f"{level.key}: rows must have equal length"
        self.ghost_paths = level.ghost_paths
        self.terrain: List[List[str]] = []
        self.start: Vec = (0, 0)
        self.goal: Vec = (0, 0)
        self.pellets: List[Vec] = []
        self.fruits: List[Vec] = []
        self.warps: List[Vec] = []
        self.discount_pos: Optional[Vec] = None

        for y, row in enumerate(self.layout):
            terrain_row: List[str] = []
            for x, ch in enumerate(row):
                terrain = "."
                if ch in "#~HXAD":
                    terrain = ch
                    if ch == "D":
                        if self.discount_pos is not None:
                            raise ValueError(f"{level.key}: only one discount tile (D) is supported")
                        self.discount_pos = (x, y)
                elif ch == "P":
                    terrain = "P"
                    self.warps.append((x, y))
                elif ch == "F":
                    self.pellets.append((x, y))
                elif ch == "R":
                    self.fruits.append((x, y))
                elif ch == "C":
                    self.goal = (x, y)
                elif ch == "S":
                    self.start = (x, y)
                terrain_row.append(terrain)
            self.terrain.append(terrain_row)

        self.pellet_ids = {pos: i for i, pos in enumerate(self.pellets)}
        self.fruit_ids = {pos: i for i, pos in enumerate(self.fruits)}
        self.fruit_requirements = list(level.fruit_requirements)  # pellets needed before fruit i counts
        assert len(self.fruit_requirements) == len(self.fruits), f"{level.key}: one requirement per fruit"
        assert sum(r.count('S') for r in self.layout) == 1 and sum(r.count('C') for r in self.layout) == 1
        assert sum(r.count('D') for r in self.layout) <= 1, f"{level.key}: at most one discount tile is supported"
        self.all_pellets_mask = (1 << len(self.pellets)) - 1
        self.all_fruits_mask = (1 << len(self.fruits)) - 1
        self.period = 1
        for path in self.ghost_paths:
            self.period = math.lcm(self.period, len(path))
        self.ghost_table = [[p[t % len(p)] for p in self.ghost_paths] for t in range(self.period)]

    # --- basic queries ------------------------------------------------------
    def initial_state(self) -> SearchState:
        return SearchState(self.start[0], self.start[1], 0, 0, 0, 0, 0, False)

    def in_bounds(self, pos: Vec) -> bool:
        return 0 <= pos[0] < self.w and 0 <= pos[1] < self.h

    def terrain_at(self, pos: Vec) -> str:
        return self.terrain[pos[1]][pos[0]]

    def passable(self, pos: Vec) -> bool:
        return self.in_bounds(pos) and self.terrain_at(pos) not in "#H"

    def ghost_positions(self, t: int) -> List[Vec]:
        return self.ghost_table[t % self.period]

    def warp_exit(self, pos: Vec) -> Vec:
        if pos not in self.warps:
            return pos
        return self.warps[(self.warps.index(pos) + 1) % len(self.warps)]

    def tile_cost(self, pos: Vec) -> float:
        if self.terrain_at(pos) == "~":
            return SLOW_COST
        if pos in self.fruit_ids:
            return FRUIT_COST
        return FLOOR_COST

    # --- transition model ---------------------------------------------------
    def ghost_swap(self, old_pos: Vec, new_pos: Vec, t: int, nt: int) -> bool:
        """Pac-Man and a ghost swapping tiles in one step counts as a collision."""
        old_g, new_g = self.ghost_positions(t), self.ghost_positions(nt)
        return any(o == new_pos and n == old_pos for o, n in zip(old_g, new_g))

    def apply_objectives(self, pos: Vec, pellets: int, fruits: int) -> Tuple[int, int]:
        if pos in self.pellet_ids:
            pellets |= 1 << self.pellet_ids[pos]
        if pos in self.fruit_ids:
            fid = self.fruit_ids[pos]
            if pellets.bit_count() >= self.fruit_requirements[fid]:
                fruits |= 1 << fid
        return pellets, fruits

    def is_goal(self, state: SearchState) -> bool:
        return (
            state.pos == self.goal
            and state.pellets == self.all_pellets_mask
            and state.fruits == self.all_fruits_mask
        )

    def step(self, state: SearchState, action: str) -> Optional[Tuple[SearchState, float]]:
        dx, dy = DIRS[action]
        old_pos = state.pos
        entry_pos = (state.x + dx, state.y + dy)
        nt = (state.t + 1) % self.period

        if action == "W":
            new_pos = old_pos
        else:
            if not self.passable(entry_pos):
                return None
            new_pos = self.warp_exit(entry_pos)

        if new_pos in self.ghost_positions(nt):
            return None
        if self.ghost_swap(old_pos, new_pos, state.t, nt):
            return None

        pellets, fruits = self.apply_objectives(new_pos, state.pellets, state.fruits)

        # The discount applies to the next five ACTIONS, including waits.
        # It halves the base action cost: wait cost, tile-entry cost, and any
        # portal surcharge. The action that collects D is not discounted by
        # that newly collected item.
        discount_remaining = state.discount_remaining
        discount_collected = state.discount_collected
        if action == "W":
            action_cost = WAIT_COST
        else:
            action_cost = self.tile_cost(entry_pos) + (WARP_EXTRA if entry_pos != new_pos else 0.0)

        if discount_remaining > 0:
            action_cost *= DISCOUNT_FACTOR
            discount_remaining -= 1
        cost = action_cost

        # Poison is independent: its surcharge is added AFTER the action-cost
        # discount and is never itself discounted.
        poison = state.poison
        if poison > 0:
            cost += POISON_EXTRA
            poison -= 1

        if action != "W":  # special tiles activate after the entry action is charged
            tile = self.terrain_at(new_pos)
            if tile == "X":
                poison = POISON_STEPS
            elif tile == "A":
                poison = 0
            elif tile == "D" and not discount_collected:
                discount_collected = True
                discount_remaining = DISCOUNT_STEPS

        return SearchState(
            new_pos[0], new_pos[1], pellets, fruits, nt, poison,
            discount_remaining, discount_collected
        ), cost

    def neighbors(self, state: SearchState) -> Iterable[Tuple[str, SearchState, float]]:
        for action in ("R", "U", "D", "L", "W"):
            result = self.step(state, action)
            if result is not None:
                yield action, result[0], result[1]

    # --- static maze information for student-designed heuristics ------------
    def static_positions(self) -> List[Vec]:
        """All traversable positions, including portals."""
        return [
            (x, y)
            for y in range(self.h)
            for x in range(self.w)
            if self.terrain[y][x] not in "#H"
        ]

    def static_successors(self, pos: Vec) -> List[Tuple[Vec, float]]:
        """Moves on the static maze, ignoring ghosts, waiting, and poison.

        Each edge includes the normal movement cost of entering its tile,
        including slow tiles, fruit tiles, and portal surcharge. These are
        undiscounted base costs; a heuristic must model the discount state.
        """
        result: List[Tuple[Vec, float]] = []
        for action in ("R", "U", "D", "L"):
            dx, dy = DIRS[action]
            entry = (pos[0] + dx, pos[1] + dy)
            if not self.passable(entry):
                continue
            dest = self.warp_exit(entry)
            cost = self.tile_cost(entry) + (WARP_EXTRA if dest != entry else 0.0)
            result.append((dest, cost))
        return result


# ----------------------------------------------------------------------------
# The interface students see
# ----------------------------------------------------------------------------
class PacmanSearchProblem:
    def __init__(self, world: World, start: SearchState, node_limit: int) -> None:
        self._world = world
        self._start = start
        self._limit = node_limit
        self._seen: Set[SearchState] = set()
        self.expanded = 0
        self.repeated = 0

    def get_start_state(self) -> SearchState:
        return self._start

    def is_goal_state(self, state: SearchState) -> bool:
        return self._world.is_goal(state)

    def get_successors(self, state: SearchState) -> List[Tuple[SearchState, str, float]]:
        self.expanded += 1
        if self.expanded > self._limit:
            raise SearchLimitReached()
        if state in self._seen:
            self.repeated += 1
        self._seen.add(state)
        return [(child, action, cost) for action, child, cost in self._world.neighbors(state)]

    # The following read-only queries expose map facts so students can design
    # their own heuristic. No heuristic implementation is provided here.
    def get_goal_position(self) -> Vec:
        return self._world.goal

    def get_pellet_positions(self) -> Tuple[Vec, ...]:
        return tuple(self._world.pellets)

    def get_fruit_positions(self) -> Tuple[Vec, ...]:
        return tuple(self._world.fruits)

    def get_discount_position(self) -> Optional[Vec]:
        """Return the one-time discount tile position, or None if the map has none."""
        return self._world.discount_pos

    def get_static_positions(self) -> Tuple[Vec, ...]:
        return tuple(self._world.static_positions())

    def get_static_successors(self, pos: Vec) -> List[Tuple[Vec, float]]:
        return self._world.static_successors(pos)


def run_search(world: World, start: SearchState, algorithm: str, module, node_limit: Optional[int] = None) -> SearchResult:
    """Runs a student function, then replays and validates the returned plan."""
    problem = PacmanSearchProblem(world, start, node_limit or world.level.node_limit)
    begin = time.perf_counter()

    def finish(found: bool, states, actions, cost, msg) -> SearchResult:
        ms = (time.perf_counter() - begin) * 1000.0
        return SearchResult(algorithm, found, states, actions, cost, problem.expanded, ms, msg, problem.repeated)

    try:
        plan = getattr(module, ALGORITHMS[algorithm])(problem)
    except NotImplementedError:
        return finish(False, [], [], 0.0, "Not implemented yet")
    except SearchLimitReached:
        return finish(False, [], [], 0.0, "Node limit reached")
    except Exception as exc:  # student bug: show it instead of crashing the GUI
        return finish(False, [], [], 0.0, f"Error: {type(exc).__name__}: {exc}"[:40])

    if plan is None:
        return finish(False, [], [], 0.0, "No plan found")

    states, cost, state = [start], 0.0, start
    for i, action in enumerate(plan):
        step = world.step(state, action) if action in DIRS else None
        if step is None:
            return finish(False, [], [], 0.0, f"Illegal action {action!r} at step {i}")
        state = step[0]
        cost += step[1]
        states.append(state)
    if not world.is_goal(state):
        return finish(False, [], [], 0.0, "Plan does not reach the goal")
    return finish(True, states, list(plan), cost, "Solved")


# ----------------------------------------------------------------------------
# Drawing helpers (everything is procedural -- no image assets)
# ----------------------------------------------------------------------------
def draw_pacman(surf: pygame.Surface, center: Tuple[float, float], direction: str, mouth: float, r: int = 21, color=YELLOW) -> None:
    base = {"R": 0, "U": 90, "L": 180, "D": 270}.get(direction, 0)
    cx, cy = center
    pts = [(cx, cy)]
    a = base + mouth
    end = base + 360 - mouth
    while a <= end:
        rad = math.radians(a)
        pts.append((cx + r * math.cos(rad), cy - r * math.sin(rad)))
        a += 6
    rad = math.radians(end)
    pts.append((cx + r * math.cos(rad), cy - r * math.sin(rad)))
    pygame.draw.polygon(surf, color, pts)
    f = r / 21
    if base in (90, 270):
        eye = (cx + 8 * f, cy - 2 * f)
    else:
        eye = (cx + (-3 if base == 0 else 3) * f, cy - r * 0.55)
    pygame.draw.circle(surf, BLACK, (int(eye[0]), int(eye[1])), max(2, int(3 * f)))


def draw_ghost(surf: pygame.Surface, center: Tuple[float, float], color, look: Vec, phase: float, r: int = 20) -> None:
    cx, cy = center
    f = r / 20
    pygame.draw.circle(surf, color, (int(cx), int(cy - 3 * f)), r)
    pygame.draw.rect(surf, color, (cx - r, cy - 3 * f, 2 * r, r + f))
    n = 4
    w = 2 * r / n
    base_y = cy + r - 2 * f
    wig = 3 * f if int(phase * 6) % 2 == 0 else -3 * f
    pts = [(cx - r, base_y - 8 * f)]
    for i in range(n):
        x0 = cx - r + i * w
        pts.append((x0, base_y + (wig if i % 2 == 0 else -wig)))
        pts.append((x0 + w / 2, base_y - 6 * f + (-wig if i % 2 == 0 else wig)))
    pts += [(cx + r, base_y), (cx + r, base_y - 8 * f)]
    pygame.draw.polygon(surf, color, pts)
    for ex in (-7 * f, 7 * f):
        pygame.draw.ellipse(surf, (255, 255, 255), (cx + ex - 5 * f, cy - 11 * f, 10 * f, 13 * f))
        pygame.draw.circle(surf, (20, 30, 200), (int(cx + ex + look[0] * 2 * f), int(cy - 5 * f + look[1] * 3 * f)), max(2, int(3 * f)))


def draw_fruit(surf: pygame.Surface, center: Tuple[float, float], kind: int, alpha: int = 255, scale: float = 1.0) -> None:
    size = 44
    tmp = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    if kind == 0:  # cherry
        pygame.draw.line(tmp, (60, 170, 60), (c - 7, c + 4), (c + 3, c - 14), 2)
        pygame.draw.line(tmp, (60, 170, 60), (c + 7, c + 6), (c + 3, c - 14), 2)
        pygame.draw.circle(tmp, (230, 20, 40), (c - 7, c + 7), 8)
        pygame.draw.circle(tmp, (230, 20, 40), (c + 8, c + 9), 8)
        pygame.draw.circle(tmp, (255, 160, 170), (c - 10, c + 4), 2)
    elif kind == 1:  # strawberry
        pygame.draw.polygon(tmp, (225, 30, 60), [(c - 12, c - 6), (c + 12, c - 6), (c + 6, c + 14), (c, c + 17), (c - 6, c + 14)])
        pygame.draw.polygon(tmp, (60, 190, 70), [(c - 9, c - 8), (c, c - 14), (c + 9, c - 8), (c, c - 4)])
        for sx, sy in ((-5, 0), (4, 1), (-1, 7), (6, 7), (-6, 8)):
            pygame.draw.circle(tmp, (255, 235, 120), (c + sx, c + sy), 1)
    else:  # orange
        pygame.draw.circle(tmp, (255, 150, 20), (c, c + 2), 13)
        pygame.draw.ellipse(tmp, (60, 190, 70), (c - 1, c - 15, 11, 6))
        pygame.draw.circle(tmp, (255, 205, 110), (c - 5, c - 2), 3)
    if scale != 1.0:
        tmp = pygame.transform.smoothscale(tmp, (int(size * scale), int(size * scale)))
    tmp.set_alpha(alpha)
    surf.blit(tmp, tmp.get_rect(center=(int(center[0]), int(center[1]))))


@dataclass
class Button:
    rect: pygame.Rect
    label: str
    command: str
    hotkey: str

    def contains(self, pos: Vec) -> bool:
        return self.rect.collidepoint(pos)


# ----------------------------------------------------------------------------
# Game / GUI
# ----------------------------------------------------------------------------
class PacmanGame:
    def __init__(self, screen: pygame.Surface, search_module, level_index: int = 0) -> None:
        self.screen = screen
        self.search_module = search_module
        self.font = pygame.font.SysFont("segoeui,arial", 18)
        self.small_font = pygame.font.SysFont("segoeui,arial", 14)
        self.tiny_font = pygame.font.SysFont("segoeui,arial", 10, bold=True)
        self.badge_font = pygame.font.SysFont("segoeui,arial", 11, bold=True)
        self.big_font = pygame.font.SysFont("segoeui,arial", 28, bold=True)
        self.clock_accum = 0.0
        self.auto_timer = 0.0
        self.auto_interval = 0.14
        self.auto_states: deque[SearchState] = deque()
        self.auto_actions: deque[str] = deque()
        self.path_preview: List[SearchState] = []
        self.path_preview_actions: List[str] = []
        self.last_result: Optional[SearchResult] = None
        self.buttons = self._make_buttons()
        self.map_buttons = [
            Button(pygame.Rect(PANEL_X + 24, 88, 36, 32), "<", "PREV", "["),
            Button(pygame.Rect(PANEL_X + 24 + 294 - 36, 88, 36, 32), ">", "NEXT", "]"),
        ]
        self.load_level(level_index)

    def _make_buttons(self) -> List[Button]:
        specs = [("BFS", "BFS", "1"), ("DFS", "DFS", "2"), ("UCS", "UCS", "3"),
                 ("Greedy", "Greedy", "4"), ("A*", "A*", "5"), ("Reset", "RESET", "R")]
        buttons = []
        x, y, gap_x, gap_y = PANEL_X + 24, 352, 14, 12
        for i, (label, command, hotkey) in enumerate(specs):
            rect = pygame.Rect(x + (i % 2) * (BUTTON_W + gap_x), y + (i // 2) * (BUTTON_H + gap_y), BUTTON_W, BUTTON_H)
            buttons.append(Button(rect, label, command, hotkey))
        return buttons

    # --- level / state handling ---------------------------------------------
    def load_level(self, index: int) -> None:
        self.level_index = index % len(LEVELS)
        self.level = LEVELS[self.level_index]
        self.world = World(self.level)
        self.tile = max(16, min(56, AREA_W // self.world.w, AREA_H // self.world.h))
        self.k = self.tile / 56
        self.ox = AREA_X + (AREA_W - self.world.w * self.tile) // 2
        self.oy = AREA_Y + (AREA_H - self.world.h * self.tile) // 2
        self.reset()

    def reset(self) -> None:
        self.state = self.world.initial_state()
        self.prev_pos = self.state.pos
        self.prev_t = self.state.t
        self.anim = 1.0
        self.anim_dur = 0.12
        self.eaten_dots: Set[Vec] = {self.state.pos}
        self.auto_states.clear()
        self.auto_actions.clear()
        self.path_preview = []
        self.path_preview_actions = []
        self.last_result = None
        self.status = "Manual control"
        self.selected_algorithm = ""
        self.direction = "R"
        self.finished = False

    def _move_to(self, new_state: SearchState, action: str) -> None:
        self.prev_pos, self.prev_t = self.state.pos, self.state.t
        self.state = new_state
        self.anim = 0.0
        self.eaten_dots.add(new_state.pos)
        if action in ("U", "D", "L", "R"):
            self.direction = action

    def run_algorithm(self, algorithm: str) -> None:
        self.status = f"{algorithm} searching..."
        self.draw()
        pygame.event.pump()
        res = run_search(self.world, self.state, algorithm, self.search_module)
        self.last_result = res
        self.selected_algorithm = algorithm
        self.path_preview = res.states[:]
        self.path_preview_actions = res.actions[:]
        self.auto_states.clear()
        self.auto_actions.clear()
        if res.found:
            self.auto_states = deque(res.states[1:])
            self.auto_actions = deque(res.actions)
            steps = max(1, len(res.states) - 1)
            self.auto_interval = 0.14 if steps <= 120 else max(0.015, 10.0 / steps)
            self.anim_dur = min(0.12, self.auto_interval * 0.9)
            self.status = f"{algorithm} plan ready"
        else:
            self.status = res.message

    def try_action(self, action: str) -> None:
        if self.finished:
            return
        self.auto_states.clear()
        self.auto_actions.clear()
        self.path_preview = []
        self.path_preview_actions = []
        step = self.world.step(self.state, action)
        if step is None:
            self.status = "Blocked"
            return
        self.anim_dur = 0.12
        self._move_to(step[0], action)
        self.finished = self.world.is_goal(self.state)
        self.status = "Level clear!" if self.finished else "Manual control"

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.map_buttons:
                if button.contains(event.pos):
                    self.load_level(self.level_index + (1 if button.command == "NEXT" else -1))
                    return True
            for button in self.buttons:
                if button.contains(event.pos):
                    if button.command == "RESET":
                        self.reset()
                    else:
                        self.run_algorithm(button.command)
                    return True
        if event.type == pygame.KEYDOWN:
            keymap = {pygame.K_UP: "U", pygame.K_w: "U", pygame.K_DOWN: "D", pygame.K_s: "D",
                      pygame.K_LEFT: "L", pygame.K_a: "L", pygame.K_RIGHT: "R", pygame.K_d: "R",
                      pygame.K_SPACE: "W"}
            algo_keys = {pygame.K_1: "BFS", pygame.K_2: "DFS", pygame.K_3: "UCS", pygame.K_4: "Greedy", pygame.K_5: "A*"}
            if event.key in (pygame.K_ESCAPE, pygame.K_q):
                return False
            if event.key in (pygame.K_RIGHTBRACKET, pygame.K_PAGEDOWN):
                self.load_level(self.level_index + 1)
            elif event.key in (pygame.K_LEFTBRACKET, pygame.K_PAGEUP):
                self.load_level(self.level_index - 1)
            elif event.key == pygame.K_r:
                self.reset()
            elif event.key in algo_keys:
                self.run_algorithm(algo_keys[event.key])
            elif event.key in keymap:
                self.try_action(keymap[event.key])
        return True

    def update(self, dt: float) -> None:
        self.clock_accum += dt
        if self.anim < 1.0:
            self.anim = min(1.0, self.anim + dt / self.anim_dur)
        self.auto_timer += dt
        if self.auto_states and self.auto_timer >= self.auto_interval:
            self.auto_timer = 0.0
            action = self.auto_actions.popleft() if self.auto_actions else "W"
            self._move_to(self.auto_states.popleft(), action)
            if not self.auto_states:
                self.finished = self.world.is_goal(self.state)
                self.status = "Level clear!" if self.finished else "Plan finished"

    # --- drawing ------------------------------------------------------------
    def cell_rect(self, pos: Vec) -> pygame.Rect:
        return pygame.Rect(self.ox + pos[0] * self.tile, self.oy + pos[1] * self.tile, self.tile, self.tile)

    def _lerp(self, a: Vec, b: Vec) -> Tuple[float, float]:
        ca, cb = self.cell_rect(a).center, self.cell_rect(b).center
        if manhattan(a, b) != 1:
            return cb
        k = self.anim
        return ca[0] + (cb[0] - ca[0]) * k, ca[1] + (cb[1] - ca[1]) * k

    def draw(self) -> None:
        self.screen.fill(BLACK)
        self._draw_header()
        self._draw_board()
        self._draw_panel()
        hint = self.small_font.render("Arrows/WASD move   Space wait   1-5 run search   [ ] switch map   R reset   Esc quit", True, (110, 130, 150))
        self.screen.blit(hint, (AREA_X, HEIGHT - 24))
        pygame.display.flip()

    def _draw_header(self) -> None:
        title = self.big_font.render("PAC-MAN SEARCH", True, YELLOW)
        self.screen.blit(title, (AREA_X, 28))
        draw_pacman(self.screen, (AREA_X + 282, 44), "R", 25 + 20 * abs(math.sin(self.clock_accum * 8)), 16)
        for i in range(4):
            pygame.draw.circle(self.screen, DOT, (AREA_X + 318 + i * 22, 44), 3)

    def _wall_edges(self, pos: Vec, rect: pygame.Rect) -> None:
        pygame.draw.rect(self.screen, WALL_FILL, rect)
        x, y = pos
        sides = {
            (0, -1): (rect.topleft, rect.topright), (0, 1): (rect.bottomleft, rect.bottomright),
            (-1, 0): (rect.topleft, rect.bottomleft), (1, 0): (rect.topright, rect.bottomright),
        }
        for (dx, dy), (p1, p2) in sides.items():
            n = (x + dx, y + dy)
            if not self.world.in_bounds(n) or self.world.terrain_at(n) not in "#H":
                pygame.draw.line(self.screen, WALL_EDGE, p1, p2, 3)

    def _draw_board(self) -> None:
        w = self.world
        board = pygame.Rect(self.ox - 6, self.oy - 6, w.w * self.tile + 12, w.h * self.tile + 12)
        pygame.draw.rect(self.screen, WALL_EDGE, board, 3, border_radius=10)
        specials = set(w.pellets) | set(w.fruits) | {w.goal, w.start}
        if w.discount_pos is not None:
            specials.add(w.discount_pos)
        K = self.k

        for y in range(w.h):
            for x in range(w.w):
                pos = (x, y)
                rect = self.cell_rect(pos)
                t = w.terrain_at(pos)
                if t == "#":
                    self._wall_edges(pos, rect)
                elif t == "~":
                    pygame.draw.rect(self.screen, (34, 12, 58), rect.inflate(-4, -4), border_radius=5)
                    for k in range(3):
                        pts = [(rect.x + (8 + i * 4) * K, rect.y + (16 + k * 12) * K + math.sin(self.clock_accum * 3 + i * 0.9 + k) * 2) for i in range(11)]
                        pygame.draw.lines(self.screen, (150, 80, 220), False, pts, 2)
                elif t == "P":
                    self._draw_warp(rect, w.warps.index(pos))
                elif t == "X":
                    self._draw_poison(rect, x * 7 + y)
                elif t == "A":
                    self._draw_antidote(rect)
                elif t == "D":
                    self._draw_discount(rect, w.discount_pos == pos and self.state.discount_collected)
                elif t == "." and pos not in specials and pos not in self.eaten_dots:
                    pygame.draw.circle(self.screen, DOT, rect.center, max(2, int(3 * K)))

        self._draw_house()
        self._draw_path_preview()
        self._draw_goal()
        self._draw_objectives()
        self._draw_ghosts()
        self._draw_player()
        if self.finished:
            self._draw_clear_banner()

    def _draw_clear_banner(self) -> None:
        text = self.big_font.render("LEVEL CLEAR!", True, YELLOW)
        sub = self.small_font.render("] next map    R replay", True, UI_TEXT)
        box = pygame.Rect(0, 0, max(text.get_width(), sub.get_width()) + 50, 84)
        box.center = (self.ox + self.world.w * self.tile // 2, self.oy + self.world.h * self.tile // 2)
        pygame.draw.rect(self.screen, (0, 0, 0), box, border_radius=10)
        pygame.draw.rect(self.screen, YELLOW, box, 3, border_radius=10)
        self.screen.blit(text, text.get_rect(center=(box.centerx, box.y + 32)))
        self.screen.blit(sub, sub.get_rect(center=(box.centerx, box.y + 63)))

    def _draw_house(self) -> None:
        w = self.world
        cells = [(x, y) for y in range(w.h) for x in range(w.w) if w.terrain_at((x, y)) == "H"]
        if not cells:
            return
        x0, x1 = min(c[0] for c in cells), max(c[0] for c in cells)
        y0, y1 = min(c[1] for c in cells), max(c[1] for c in cells)
        box = self.cell_rect((x0, y0)).union(self.cell_rect((x1, y1)))
        pygame.draw.rect(self.screen, BLACK, box)
        pygame.draw.rect(self.screen, WALL_EDGE, box, 3)
        door = pygame.Rect(0, 0, self.tile, 5)
        door.midtop = (box.centerx, box.top - 1)
        pygame.draw.rect(self.screen, (255, 150, 220), door)

    def _draw_poison(self, rect: pygame.Rect, seed: int) -> None:
        pygame.draw.rect(self.screen, (20, 60, 20), rect.inflate(-4, -4), border_radius=6)
        pygame.draw.rect(self.screen, (90, 220, 70), rect.inflate(-4, -4), 2, border_radius=6)
        for i in range(3):
            phase = (self.clock_accum * 0.8 + i * 0.33 + seed * 0.13) % 1.0
            bx = rect.x + rect.w * (0.25 + 0.25 * i)
            by = rect.bottom - 6 - phase * rect.h * 0.6
            pygame.draw.circle(self.screen, (150, 255, 110), (int(bx), int(by)), max(2, int(4 * self.k * (1 - phase * 0.5))), 1)
        skull = self.tiny_font.render("X", True, (170, 255, 130))
        self.screen.blit(skull, skull.get_rect(center=(rect.centerx, rect.centery - 2)))

    def _draw_antidote(self, rect: pygame.Rect) -> None:
        r = int(16 * self.k)
        pygame.draw.circle(self.screen, (240, 240, 250), rect.center, r)
        arm = max(3, int(r * 0.7))
        pygame.draw.rect(self.screen, (50, 200, 90), (rect.centerx - arm // 3, rect.centery - arm, 2 * (arm // 3) + 1, 2 * arm))
        pygame.draw.rect(self.screen, (50, 200, 90), (rect.centerx - arm, rect.centery - arm // 3, 2 * arm, 2 * (arm // 3) + 1))

    def _draw_discount(self, rect: pygame.Rect, collected: bool) -> None:
        """Draw the one-time five-action 50% discount collectible."""
        fill = (76, 61, 20) if collected else (115, 82, 12)
        border = (112, 105, 76) if collected else (255, 205, 65)
        pygame.draw.rect(self.screen, fill, rect.inflate(-4, -4), border_radius=6)
        pygame.draw.rect(self.screen, border, rect.inflate(-4, -4), 2, border_radius=6)
        label = self.tiny_font.render("50%", True, (170, 170, 160) if collected else (255, 238, 160))
        self.screen.blit(label, label.get_rect(center=rect.center))

    def _draw_warp(self, rect: pygame.Rect, index: int) -> None:
        colors = [(255, 120, 40), (60, 180, 255), (120, 255, 120)]
        col = colors[index % len(colors)]
        for k in range(4):
            r = int((7 + k * 5) * self.k) + int(math.sin(self.clock_accum * 4 - k) * 1.5)
            pygame.draw.circle(self.screen, col, rect.center, max(2, r), 2)
        label = self.small_font.render("ABC"[index % 3], True, (255, 255, 255))
        self.screen.blit(label, label.get_rect(center=rect.center))

    def _draw_path_preview(self) -> None:
        for idx, state in enumerate(self.path_preview[1:]):
            rect = self.cell_rect(state.pos)
            action = self.path_preview_actions[idx] if idx < len(self.path_preview_actions) else "W"
            overlay = pygame.Surface((self.tile, self.tile), pygame.SRCALPHA)
            pygame.draw.rect(overlay, (40, 140, 170, 70), overlay.get_rect().inflate(-8, -8), border_radius=6)
            pygame.draw.rect(overlay, (*CYAN, 150), overlay.get_rect().inflate(-8, -8), 1, border_radius=6)
            self.screen.blit(overlay, rect)
            self._draw_direction_arrow(rect, action)

    def _draw_direction_arrow(self, rect: pygame.Rect, action: str) -> None:
        if action == "W":
            pygame.draw.circle(self.screen, (122, 245, 255), rect.center, 5, 2)
            return
        dx, dy = DIRS[action]
        start = (rect.centerx - dx * 6, rect.centery - dy * 6)
        end = (rect.centerx + dx * 6, rect.centery + dy * 6)
        pygame.draw.line(self.screen, (143, 246, 255), start, end, 2)
        px, py = -dy, dx
        tip = (end[0] + dx * 4, end[1] + dy * 4)
        pygame.draw.polygon(self.screen, (224, 254, 255),
                            [tip, (end[0] + px * 4, end[1] + py * 4), (end[0] - px * 4, end[1] - py * 4)])

    def _draw_goal(self) -> None:
        w, s = self.world, self.state
        rect = self.cell_rect(w.goal)
        ready = s.pellets == w.all_pellets_mask and s.fruits == w.all_fruits_mask
        col = (255, 215, 0) if ready else (110, 100, 60)
        pulse = int(math.sin(self.clock_accum * 5) * 2) if ready else 0
        pygame.draw.circle(self.screen, col, rect.center, int(22 * self.k) + pulse, 2)
        pygame.draw.circle(self.screen, col, rect.center, int(12 * self.k), 1)
        txt = self.tiny_font.render("EXIT", True, col)
        self.screen.blit(txt, txt.get_rect(center=rect.center))

    def _draw_objectives(self) -> None:
        w, s = self.world, self.state
        for i, pos in enumerate(w.pellets):
            c = self.cell_rect(pos).center
            if s.pellets >> i & 1:
                continue
            r = int((9 + abs(math.sin(self.clock_accum * 5 + i)) * 4) * self.k)
            pygame.draw.circle(self.screen, (255, 235, 200), c, r)

        for i, pos in enumerate(w.fruits):
            rect = self.cell_rect(pos)
            eaten = bool(s.fruits >> i & 1)
            need = w.fruit_requirements[i]
            unlocked = s.pellets.bit_count() >= need
            if eaten:
                draw_fruit(self.screen, rect.center, i % 3, 50, self.k)
            else:
                bob = math.sin(self.clock_accum * 4 + i) * 1.5
                draw_fruit(self.screen, (rect.centerx, rect.centery + bob), i % 3, 255 if unlocked else 120, self.k)
            badge = (60, 220, 120) if (unlocked or eaten) else (200, 70, 90)
            pygame.draw.circle(self.screen, badge, (rect.right - 7, rect.top + 7), 7)
            txt = self.badge_font.render(str(need), True, (10, 10, 10))
            self.screen.blit(txt, txt.get_rect(center=(rect.right - 7, rect.top + 7)))

    def _draw_ghosts(self) -> None:
        w = self.world
        old, new = w.ghost_positions(self.prev_t), w.ghost_positions(self.state.t)
        for i, (a, b) in enumerate(zip(old, new)):
            center = self._lerp(a, b)
            look = (max(-1, min(1, b[0] - a[0])), max(-1, min(1, b[1] - a[1])))
            draw_ghost(self.screen, center, GHOST_COLORS[i % len(GHOST_COLORS)], look, self.clock_accum + i, int(20 * self.k))

    def _draw_player(self) -> None:
        center = self._lerp(self.prev_pos, self.state.pos)
        moving = self.anim < 1.0
        mouth = 8 + 32 * abs(math.sin(self.clock_accum * 16)) if moving else 28
        color = (150, 235, 60) if self.state.poison > 0 else YELLOW
        draw_pacman(self.screen, center, self.direction, mouth, int(21 * self.k), color)

    def _draw_panel(self) -> None:
        pygame.draw.rect(self.screen, (11, 17, 27), (PANEL_X, 0, WIDTH - PANEL_X, HEIGHT))
        pygame.draw.line(self.screen, (52, 88, 109), (PANEL_X, 0), (PANEL_X, HEIGHT), 2)
        draw_pacman(self.screen, (PANEL_X + 46, 46), "R", 25 + 20 * abs(math.sin(self.clock_accum * 8)), 22)
        self.screen.blit(self.big_font.render("Search Lab", True, (231, 246, 255)), (PANEL_X + 84, 28))
        self._draw_map_selector()
        self._draw_progress(PANEL_X + 24, 190)
        self._draw_buttons()
        self._draw_result_box()

    def _draw_map_selector(self) -> None:
        mouse = pygame.mouse.get_pos()
        for b in self.map_buttons:
            pygame.draw.rect(self.screen, (30, 60, 110) if b.contains(mouse) else (20, 38, 66), b.rect, border_radius=8)
            pygame.draw.rect(self.screen, (78, 143, 166), b.rect, 2, border_radius=8)
            text = self.font.render(b.label, True, (231, 248, 255))
            self.screen.blit(text, text.get_rect(center=b.rect.center))
        title = self.font.render(f"{self.level_index + 1}/{len(LEVELS)}  {self.level.title}", True, YELLOW)
        self.screen.blit(title, title.get_rect(center=(PANEL_X + 24 + 147, 104)))
        for i, line in enumerate(wrap_text(self.level.aspect, self.small_font, 294)[:3]):
            self.screen.blit(self.small_font.render(line, True, UI_DIM), (PANEL_X + 24, 130 + i * 17))

    def _draw_progress(self, x: int, y: int) -> None:
        rows = [("Pellets", self.state.pellets.bit_count(), len(self.world.pellets), (255, 235, 200)),
                ("Fruits", self.state.fruits.bit_count(), len(self.world.fruits), (255, 90, 90))]
        for i, (label, value, total, color) in enumerate(rows):
            row_y = y + i * 46
            self.screen.blit(self.font.render(f"{label}: {value}/{total}", True, (222, 236, 244)), (x, row_y))
            track = pygame.Rect(x, row_y + 24, 294, 10)
            pygame.draw.rect(self.screen, (36, 49, 63), track, border_radius=5)
            fill = int(track.w * value / total) if total else 0
            if fill:
                pygame.draw.rect(self.screen, color, (track.x, track.y, fill, track.h), border_radius=5)
        phase = self.small_font.render(f"Ghost phase: {self.state.t}/{self.world.period - 1}", True, (155, 179, 193))
        self.screen.blit(phase, (x, y + 94))
        if self.state.poison > 0:
            pz = self.small_font.render(f"POISON: {self.state.poison}", True, (150, 235, 60))
            self.screen.blit(pz, (x + 150, y + 94))
        if self.state.discount_remaining > 0:
            dc = self.small_font.render(f"50% DISCOUNT: {self.state.discount_remaining} actions", True, (255, 210, 90))
            self.screen.blit(dc, (x, y + 116))
        self.screen.blit(self.font.render(self.status, True, (122, 243, 255)), (x, y + 140))

    def _draw_buttons(self) -> None:
        mouse = pygame.mouse.get_pos()
        for b in self.buttons:
            active = b.command == self.selected_algorithm
            hover = b.contains(mouse)
            pygame.draw.rect(self.screen, (30, 60, 110) if hover else (20, 38, 66), b.rect, border_radius=8)
            border = YELLOW if active else ((143, 238, 255) if hover else (78, 143, 166))
            pygame.draw.rect(self.screen, border, b.rect, 2, border_radius=8)
            text = self.font.render(b.label, True, (231, 248, 255))
            self.screen.blit(text, text.get_rect(center=b.rect.center))
            hk = self.small_font.render(b.hotkey, True, (132, 205, 224))
            self.screen.blit(hk, (b.rect.right - 16, b.rect.top + 4))

    def _draw_result_box(self) -> None:
        box = pygame.Rect(PANEL_X + 24, 510, 302, 180)
        pygame.draw.rect(self.screen, (15, 26, 38), box, border_radius=8)
        pygame.draw.rect(self.screen, (50, 83, 101), box, 1, border_radius=8)
        if self.last_result is None:
            lines = ["Eat every power pellet.", "Eat fruits (need N pellets).", "Avoid the ghosts.", "Reach the EXIT."]
        else:
            r = self.last_result
            lines = [f"Algorithm: {r.algorithm}", f"Result: {r.message}", f"Steps: {max(0, len(r.states) - 1)}",
                     f"Path cost: {r.cost:.1f}", f"Expanded: {r.expanded}", f"Runtime: {r.elapsed_ms:.1f} ms"]
        for i, line in enumerate(lines):
            color = UI_TEXT if i == 0 else UI_DIM
            self.screen.blit(self.font.render(line, True, color), (box.x + 18, box.y + 14 + i * 26))


def wrap_text(text: str, font: pygame.font.Font, width: int) -> List[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if font.size(trial)[0] <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ----------------------------------------------------------------------------
# Entry points
# ----------------------------------------------------------------------------
def load_search(use_solution: bool):
    return importlib.import_module("search_solution" if use_solution else "search")


def check(module, only: Optional[str] = None) -> None:
    for level in LEVELS:
        if only and level.key != only:
            continue
        world = World(level)
        start = world.initial_state()
        print(f"\n== {level.title} ({level.key}) ==  {level.aspect}")
        print(f"{'Algo':<8}{'Result':<24}{'Steps':>6}{'Cost':>8}{'Expanded':>10}{'ms':>9}")
        for name in ALGORITHMS:
            r = run_search(world, start, name, module)
            print(f"{name:<8}{r.message:<24}{max(0, len(r.states) - 1):>6}{r.cost:>8.1f}{r.expanded:>10}{r.elapsed_ms:>9.0f}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solution", action="store_true", help="use search_solution.py")
    parser.add_argument("--check", action="store_true", help="headless run of all algorithms")
    parser.add_argument("--map", default=None, help="map key, e.g. costs (see levels.py)")
    args = parser.parse_args()
    module = load_search(args.solution)
    if args.check:
        check(module, args.map)
        return

    pygame.init()
    pygame.display.set_caption("Pac-Man Search")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    game = PacmanGame(screen, module, level_by_key(args.map) if args.map else 0)
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            running = game.handle_event(event)
            if not running:
                break
        game.update(dt)
        game.draw()
    pygame.quit()


if __name__ == "__main__":
    main()
