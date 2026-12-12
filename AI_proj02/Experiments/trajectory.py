"""Small experiment for question 12: how does the search move around when the
variable selection policy is `random` versus `max_conflicts`?

For one run (walk = 0, 10000 steps) we log the cell that was repaired in every step and
a hash of the whole board after the step, then measure:
  * how many different cells were repaired in the second half of the run
  * how many of the boards in the second half had already been seen before (= the search is going in circles)
"""
import os, sys, json, random, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import load_layout
from local_search import MinConflicts


def trace(name, var_sel, seed, steps=10000, walk=0.0, tie="random"):
    random.seed(seed)
    layout, board = load_layout(name)
    log = []

    orig_select = MinConflicts.select_variable
    orig_value = MinConflicts.select_value

    def sel(self, conflicted, variable_selection="random", tie_breaking_policy="random"):
        cell = orig_select(self, conflicted, variable_selection, tie_breaking_policy)
        log.append([cell, None])
        return cell

    def val(self, r, c, random_walk_probability=0):
        v = orig_value(self, r, c, random_walk_probability)
        # board after this step = current board with (r, c) replaced
        b = tuple(tuple(x) for x in self.board)
        b = tuple(tuple(v if (i, j) == (r, c) else x for j, x in enumerate(row)) for i, row in enumerate(b))
        log[-1][1] = hash(b)
        return v

    MinConflicts.select_variable = sel
    MinConflicts.select_value = val
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            layout.local_search_solve(board, lambda: None, lambda: False, max_steps=steps,
                                      variable_selection=var_sel, tie_breaking_policy=tie,
                                      random_walk_probability=walk)
    finally:
        MinConflicts.select_variable = orig_select
        MinConflicts.select_value = orig_value
    half = len(log) // 2
    second = log[half:]
    seen = set(h for _, h in log[:half])
    repeats = 0
    for _, h in second:
        if h in seen:
            repeats += 1
        seen.add(h)
    return dict(steps=len(log), distinct_cells_second_half=len(set(c for c, _ in second)),
                repeated_boards_second_half=repeats / max(1, len(second)),
                distinct_boards_total=len(set(h for _, h in log)))


if __name__ == "__main__":
    out = []
    for name in ["Hard", "Very Hard"]:
        for var_sel in ["random", "max_conflicts"]:
            rs = [trace(name, var_sel, s) for s in range(5)]
            avg = {k: sum(r[k] for r in rs) / len(rs) for k in rs[0]}
            out.append(dict(layout=name, var_sel=var_sel, runs=len(rs), **avg))
            print(name, var_sel, {k: round(v, 3) for k, v in avg.items()}, flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "trajectory.json"), "w"), indent=1)
