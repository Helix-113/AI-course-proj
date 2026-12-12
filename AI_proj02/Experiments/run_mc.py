"""Experiment 2: Min-Conflicts experiments (independent runs with fixed seeds, so everything can be repeated)."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multiprocessing as mp
from harness import run_local, count_conflicted_cells, ALL_LAYOUTS

def job(a):
    group, label, name, ms, vs, tie, walk, seed = a
    r = run_local(name, ms, vs, tie, walk, seed=seed)
    board = r.pop("board")
    r.update(group=group, label=label, max_steps=ms, var_sel=vs, tie=tie, walk=walk, seed=seed,
             final_conflicted=0 if r["success"] else count_conflicted_cells(board))
    if group == "G4" and seed < 3:
        r["board"] = board
    return r

def tasks():
    T = []
    # G1: variable selection policy (Q12)
    for name in ["Hard", "Very Hard"]:
        for vs in ["random", "max_conflicts"]:
            for s in range(20):
                T.append(("G1a", "walk0_10k", name, 10000, vs, "random", 0.0, s))
            for s in range(10):
                T.append(("G1b", "walk0.2_50k", name, 50000, vs, "random", 0.2, s))
    for vs in ["random", "max_conflicts"]:
        for s in range(20):
            T.append(("G1c", "EH_walk0.2_10k", "Extremely Hard", 10000, vs, "random", 0.2, s))
    for tie in ["first", "More Reducing Conflicts"]:
        for s in range(10):
            T.append(("G1d", "tie_" + tie, "Very Hard", 50000, "max_conflicts", tie, 0.2, s))
    # G2: random walk probability (Q13), two independent batches
    walks = [0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7]
    for batch, base in (("A", 1000), ("B", 2000)):
        for w in walks:
            for s in range(20):
                T.append(("G2" + batch, "EH_walk", "Extremely Hard", 10000, "random", "random", w, base + s))
    for w in [0.05, 0.1, 0.2, 0.3, 0.5]:
        for s in range(10):
            T.append(("G2C", "VH_walk_30k", "Very Hard", 30000, "random", "random", w, 3000 + s))
    # G3: max_steps (Q14)
    for ms in [1000, 2000, 5000, 10000, 20000, 50000, 100000]:
        for s in range(16):
            T.append(("G3a", "VH_steps", "Very Hard", ms, "random", "random", 0.2, 4000 + s))
    for ms in [500, 1000, 2000, 5000, 10000, 20000]:
        for s in range(20):
            T.append(("G3b", "EH_steps", "Extremely Hard", ms, "random", "random", 0.2, 5000 + s))
    # G4: every layout, same parameters (Q15 + figures)
    for name in ALL_LAYOUTS:
        for s in range(20):
            T.append(("G4", "all_layouts", name, 10000, "random", "random", 0.2, s))
    return T

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    part = os.path.join(here, "results", "mc_results.jsonl")
    keyf = lambda a: (a[0], a[2], a[3], a[4], a[5], a[6], a[7])
    out, done = [], set()
    if os.path.exists(part):
        for line in open(part):
            r = json.loads(line); out.append(r)
            done.add((r["group"], r["layout"], r["max_steps"], r["var_sel"], r["tie"], r["walk"], r["seed"]))
    T = [a for a in tasks() if keyf(a) not in done]
    print(len(T), "runs left", flush=True)
    t0 = time.time()
    with mp.get_context("fork").Pool(2) as pool:
        for i, r in enumerate(pool.imap_unordered(job, T, chunksize=2), 1):
            out.append(r)
            with open(part, "a") as f:
                f.write(json.dumps(r) + "\n")
            if i % 50 == 0:
                print(f"[{i}/{len(T)}] {time.time()-t0:.0f}s", flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "mc_results.json"), "w"))
    print("done", time.time() - t0)
