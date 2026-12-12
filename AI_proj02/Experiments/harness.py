"""
Helpers used by the test / experiment scripts.
The GUI (pygame) is not needed: Layout.mycsp_solve and Layout.local_search_solve
only talk to the GUI through two callbacks (refresh, get_stop_event),
so here those two callbacks are replaced by tiny functions.
"""
import os
import sys
import io
import time
import random
import contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.environ.get("P02_PROJECT_DIR", os.path.join(os.path.dirname(HERE), "Project"))
sys.path.insert(0, PROJECT)

from board import Board                      # noqa: E402
from sudoku import Layout                    # noqa: E402
from exceptions import StopAlgorithmException  # noqa: E402
import myCSP.mycsp as mycsp                  # noqa: E402

LAYOUT_DIR = os.path.join(PROJECT, "layouts")
ALL_LAYOUTS = ["Very Easy", "Easy", "Medium", "Hard", "Very Hard",
               "Extremely Hard", "Evil", "Peaceful", "Without Solution"]


def load_layout(name):
    layout = Layout(os.path.join(LAYOUT_DIR, name + ".sudoku"))
    board = Board()
    board.layout_board = layout.get_clues()
    layout.clear_solution(board)
    return layout, board


def is_valid_solution(grid, clues=None):
    digits = set(range(1, 10))
    for i in range(9):
        if set(grid[i]) != digits:
            return False
        if {grid[r][i] for r in range(9)} != digits:
            return False
    for br in range(0, 9, 3):
        for bc in range(0, 9, 3):
            if {grid[r][c] for r in range(br, br + 3) for c in range(bc, bc + 3)} != digits:
                return False
    if clues is not None:
        for r in range(9):
            for c in range(9):
                if clues[r][c] != 0 and grid[r][c] != clues[r][c]:
                    return False
    return True


def run_csp(name, plain_dfs=False, unary=False, fc=False, ac=False,
            mrv=False, degree=False, lcv=False, timeout=None):
    """Run one CSP configuration and return a dict with the statistics."""
    layout, board = load_layout(name)
    start = time.perf_counter()
    deadline = None if timeout is None else start + timeout
    timed_out = False
    success = None

    def stop_event():
        return deadline is not None and time.perf_counter() > deadline

    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            success = layout.mycsp_solve(board, plain_dfs, unary, fc, ac, mrv, degree, lcv,
                                         lambda: None, stop_event)
    except StopAlgorithmException:
        timed_out = True
        success = None
    elapsed = time.perf_counter() - start

    result = dict(layout=name, success=bool(success), timed_out=timed_out, time=elapsed,
                  **{k: mycsp.stats[k] for k in mycsp.stats})
    if success:
        result["solution"] = [row[:] for row in board.answer_board]
    return result


def run_local(name, max_steps=10000, var_sel="random", tie="random", walk=0.0, seed=None):
    """Run Min-Conflicts through Layout.local_search_solve (the same call the GUI makes)."""
    if seed is not None:
        random.seed(seed)
    layout, board = load_layout(name)
    buf = io.StringIO()
    start = time.perf_counter()
    with contextlib.redirect_stdout(buf):
        success = layout.local_search_solve(board, lambda: None, lambda: False,
                                            max_steps=max_steps, variable_selection=var_sel,
                                            tie_breaking_policy=tie, random_walk_probability=walk)
    elapsed = time.perf_counter() - start
    steps = int(buf.getvalue().split("in ")[1].split(" steps")[0])
    final = board.answer_board if success else board.guess_board
    return dict(layout=name, success=bool(success), steps=steps, time=elapsed,
                board=[row[:] for row in final])


def count_conflicted_cells(grid):
    """Number of cells that share a row/column/block with an equal value (zeros ignored)."""
    bad = set()
    for r in range(9):
        for c in range(9):
            v = grid[r][c]
            if v == 0:
                continue
            for i in range(9):
                if i != c and grid[r][i] == v:
                    bad.add((r, c)); bad.add((r, i))
                if i != r and grid[i][c] == v:
                    bad.add((r, c)); bad.add((i, c))
            br, bc = 3 * (r // 3), 3 * (c // 3)
            for i in range(br, br + 3):
                for j in range(bc, bc + 3):
                    if (i, j) != (r, c) and grid[i][j] == v:
                        bad.add((r, c)); bad.add((i, j))
    return len(bad)
