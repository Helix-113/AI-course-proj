import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from local_search import MinConflicts

print("== MinConflicts basic unit checks")
mc = MinConflicts(load_layout("Easy")[0].get_clues())
assert all(len(mc.get_peers(r, c)) == 20 and (r, c) not in mc.get_peers(r, c) for r in range(9) for c in range(9))
print("every cell has exactly 20 peers: OK")

# a known valid solution (from Very Easy) to test is_solved / conflicts
res = run_csp("Very Easy", unary=True, fc=True, mrv=True, degree=True)
sol = res["solution"]
mc = MinConflicts(load_layout("Very Easy")[0].get_clues())
mc.board = [row[:] for row in sol]
assert mc.is_solved() and mc.get_conflicted_variables() == set()
assert all(mc.count_conflicts(r, c, sol[r][c]) == 0 for r in range(9) for c in range(9))
mc.board[0][2] = sol[0][3] if sol[0][2] != sol[0][3] else 1   # break one cell
print("is_solved on a corrupted board:", mc.is_solved(), "(expected False)")
assert not mc.is_solved()
mc.board = [row[:] for row in sol]; mc.board[4][4] = 0
assert not mc.is_solved()
print("zero cell rejected: OK")

print("\n== CSP: validity of solutions + nodes - backtracks == 81")
configs = {
 "BT":                dict(),
 "Unary+BT":          dict(unary=True),
 "Unary+FC":          dict(unary=True, fc=True),
 "Unary+AC":          dict(unary=True, ac=True),
 "FC+MRV":            dict(fc=True, mrv=True),
 "FC+MRV+Deg":        dict(fc=True, mrv=True, degree=True),
 "FC+MRV+Deg+LCV":    dict(unary=True, fc=True, mrv=True, degree=True, lcv=True),
 "AC+MRV+Deg+LCV":    dict(unary=True, ac=True, mrv=True, degree=True, lcv=True),
 "FC+Deg":            dict(fc=True, degree=True),
 "MRV":               dict(mrv=True),
}
for name in ["Very Easy", "Easy", "Peaceful"]:
    for cname, cfg in configs.items():
        r = run_csp(name, timeout=15, **cfg)
        ok = r["success"] and is_valid_solution(r["solution"], load_layout(name)[0].get_clues())
        inv = (r["nodes"] - r["backtracks"] == 81) if r["success"] else None
        print(f"{name:10s} {cname:16s} ok={ok} inv={inv} nodes={r['nodes']:6d} bt={r['backtracks']:6d} "
              f"arc={r['arc_checks']:8d} rem={r['domain_values_removed']:6d} t={r['time']:.2f}s timeout={r['timed_out']}")
        assert ok or r["timed_out"], (name, cname)
