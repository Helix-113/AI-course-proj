"""Experiment 1c: Plain DFS through the same call the GUI uses, with a time limit."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run_csp, ALL_LAYOUTS

out = []
for name in ALL_LAYOUTS:
    r = run_csp(name, plain_dfs=True, timeout=10)
    r.pop("solution", None)
    out.append(r)
    print(name, r["success"], r["timed_out"], r["nodes"], r["backtracks"], round(r["time"], 1), flush=True)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "plain_dfs.json"), "w"))
