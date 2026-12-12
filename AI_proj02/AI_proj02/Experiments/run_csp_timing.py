"""Experiment 1b: the same runs repeated 3 times, one process only, so the times are not disturbed by other jobs."""
import sys, os, json, time, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import run_csp
from run_csp_matrix import CONFIGS

PAIRS = [
    ("Hard", "U+FC+MRV+Deg"), ("Hard", "U+AC+MRV+Deg"), ("Hard", "U+FC"), ("Hard", "U+AC"),
    ("Hard", "U+FC+MRV+Deg+LCV"), ("Hard", "U+AC+MRV+Deg+LCV"),
    ("Medium", "U+FC+MRV+Deg"), ("Medium", "U+AC+MRV+Deg"), ("Medium", "U+FC"), ("Medium", "U+AC"),
    ("Evil", "U+FC+MRV+Deg"), ("Evil", "U+FC+MRV+Deg+LCV"),
    ("Very Hard", "U+FC+MRV+Deg"), ("Very Hard", "U+AC+MRV+Deg"), ("Very Hard", "U+FC"), ("Very Hard", "U+AC"),
    ("Extremely Hard", "U+FC+MRV+Deg"), ("Extremely Hard", "U+AC+MRV+Deg"), ("Extremely Hard", "U+FC"), ("Extremely Hard", "U+AC"),
    ("Without Solution", "U+FC+MRV+Deg"), ("Without Solution", "U+AC+MRV+Deg"),
]
out = []
for name, cname in PAIRS:
    times = []
    for _ in range(3):
        r = run_csp(name, timeout=120, **CONFIGS[cname])
        times.append(r["time"])
    r.pop("solution", None)
    r.update(config=cname, times=times, median_time=st.median(times))
    out.append(r)
    print(name, cname, [round(t, 3) for t in times], flush=True)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "csp_timing.json"), "w"))
