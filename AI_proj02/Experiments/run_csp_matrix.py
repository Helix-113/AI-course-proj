"""Experiment 1: every CSP configuration on every layout (single deterministic run each)."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multiprocessing as mp
from harness import run_csp, ALL_LAYOUTS

CONFIGS = {
    "BT":                dict(),
    "U+BT":              dict(unary=True),
    "U+MRV+Deg":         dict(unary=True, mrv=True, degree=True),
    "FC":                dict(fc=True),
    "FC+MRV+Deg":        dict(fc=True, mrv=True, degree=True),
    "U+FC":              dict(unary=True, fc=True),
    "U+AC":              dict(unary=True, ac=True),
    "U+FC+MRV":          dict(unary=True, fc=True, mrv=True),
    "U+FC+Deg":          dict(unary=True, fc=True, degree=True),
    "U+FC+MRV+Deg":      dict(unary=True, fc=True, mrv=True, degree=True),
    "U+AC+MRV":          dict(unary=True, ac=True, mrv=True),
    "U+AC+MRV+Deg":      dict(unary=True, ac=True, mrv=True, degree=True),
    "U+FC+LCV":          dict(unary=True, fc=True, lcv=True),
    "U+FC+MRV+Deg+LCV":  dict(unary=True, fc=True, mrv=True, degree=True, lcv=True),
    "U+AC+MRV+Deg+LCV":  dict(unary=True, ac=True, mrv=True, degree=True, lcv=True),
}
WEAK = {"BT", "U+BT", "U+MRV+Deg", "FC", "FC+MRV+Deg"}      # these ones thrash, shorter limit
LIMIT_WEAK, LIMIT = 15, 30

def job(a):
    name, cname = a
    r = run_csp(name, timeout=LIMIT_WEAK if cname in WEAK else LIMIT, **CONFIGS[cname])
    r["config"] = cname
    r["limit"] = LIMIT_WEAK if cname in WEAK else LIMIT
    return r

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    part = os.path.join(here, "results", "csp_matrix.jsonl")
    done = set()
    out = []
    if os.path.exists(part):
        for line in open(part):
            r = json.loads(line); out.append(r); done.add((r["layout"], r["config"]))
    tasks = [(n, c) for n in ALL_LAYOUTS for c in CONFIGS if (n, c) not in done]
    t0 = time.time()
    with mp.get_context("fork").Pool(2) as pool:
        for i, r in enumerate(pool.imap_unordered(job, tasks, chunksize=1), 1):
            out.append(r)
            with open(part, "a") as f:
                f.write(json.dumps(r) + "\n")
            print(f"[{i}/{len(tasks)}] {r['layout']:17s} {r['config']:18s} ok={r['success']} to={r['timed_out']} "
                  f"nodes={r['nodes']} bt={r['backtracks']} t={r['time']:.2f}  ({time.time()-t0:.0f}s)", flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "csp_matrix.json"), "w"))
