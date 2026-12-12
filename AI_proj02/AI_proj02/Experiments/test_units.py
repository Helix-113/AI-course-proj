"""Small hand-made CSPs to check every function of mycsp.py separately."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
import myCSP.mycsp as m
from myCSP.myVariable import myVariable, my_variables
from myCSP.myConstraint import myUnaryConstraint, myBinaryConstraint
from myCSP.AllDifferent import myAllDifferent

class Dummy:
    def refresh_screen(self): pass

def fresh(domains, constraints_builder):
    m.my_clear()
    vs = [myVariable(f"X{i+1}", d) for i, d in enumerate(domains)]
    m.reset_stats()
    m.my_satisfy(constraints_builder(vs))
    return vs

def show(vs):
    return {v.name: sorted(v.remaining_domain) for v in vs}

print("--- 1) the 3 variable example of the project sheet: D(X1)={1,2} D(X2)={1,2} D(X3)={1,2,3}, all different")
vs = fresh([{1, 2}, {1, 2}, {1, 2, 3}], lambda v: [myAllDifferent(v)])
print("before AC-3:", show(vs))
ok = m.arc_consistency(Dummy())
print("AC-3 returned", ok, "-> domains:", show(vs), "stats:", dict(m.stats))
assert ok and show(vs) == {"X1": [1, 2], "X2": [1, 2], "X3": [1, 2, 3]}

print("   same problem, search with FC / backtracking")
for kw in [dict(fc=False), dict(fc=True)]:
    vs = fresh([{1, 2}, {1, 2}, {1, 2, 3}], lambda v: [myAllDifferent(v)])
    r = m.backtrack(kw["fc"], False, False, False, False, Dummy())
    print("   forward_checking =", kw["fc"], "->", r, [v.value for v in vs], dict(m.stats))
    assert r and [v.value for v in vs][2] == 3

print("--- 2) revise()")
vs = fresh([{1, 2, 3}, {2}], lambda v: [myBinaryConstraint(v[0], v[1], "!=")])
changed = m.revise(vs[0], vs[1])
print("revise(X1,X2) with D(X2)={2}:", changed, show(vs), dict(m.stats))
assert changed and show(vs)["X1"] == [1, 3]
assert not m.revise(vs[0], vs[1])
vs = fresh([{1, 2, 3}, {1, 2, 3}], lambda v: [myBinaryConstraint(v[0], v[1], "<")])
m.revise(vs[0], vs[1]); m.revise(vs[1], vs[0])
print("X1<X2 after revising both directions:", show(vs))
assert show(vs) == {"X1": [1, 2], "X2": [2, 3]}

print("--- 3) forward checking")
vs = fresh([{1, 2, 3}, {1, 2, 3}, {1, 2, 3}], lambda v: [myAllDifferent(v)])
vs[0].assign(2); m.set_doms_to_values()
ok = m.forward_checking(vs[0], Dummy())
print("after X1=2:", ok, show(vs))
assert ok and show(vs) == {"X1": [2], "X2": [1, 3], "X3": [1, 3]}
vs = fresh([{1, 2}, {1}, {1, 2}], lambda v: [myAllDifferent(v)])
vs[0].assign(2); m.set_doms_to_values()
# X1=2 -> D(X2)={1} ok, D(X3)={1}; then pretend X3 is forced to 1 with X2 = 1 -> wipe out
vs2 = fresh([{1, 2}, {2}, {1, 2}], lambda v: [myAllDifferent(v)])
vs2[0].assign(2); m.set_doms_to_values()
ok = m.forward_checking(vs2[0], Dummy())
print("X1=2 while D(X2)={2}:", ok, "(False = empty domain found)")
assert not ok

print("--- 4) node consistency")
vs = fresh([range(1, 10)] * 3, lambda v: [myUnaryConstraint(v[0], 5, "="), myUnaryConstraint(v[1], 7, ">")])
ok = m.node_consistency(Dummy())
print(ok, show(vs), dict(m.stats))
assert ok and show(vs) == {"X1": [5], "X2": [8, 9], "X3": list(range(1, 10))}
vs = fresh([range(1, 4)], lambda v: [myUnaryConstraint(v[0], 5, ">")])
print("impossible unary constraint:", m.node_consistency(Dummy()))

print("--- 5) heuristics on a hand made state")
vs = fresh([{1, 2, 3}, {1, 2}, {1, 2}, {1, 2, 3, 4}],
           lambda v: [myBinaryConstraint(v[0], v[1], "!="), myBinaryConstraint(v[0], v[2], "!="), myBinaryConstraint(v[0], v[3], "!="),
                      myBinaryConstraint(v[1], v[2], "!=")])
print("static order       ->", m.select_unassigned_variable(False, False))
print("MRV list           ->", m.minimum_remaining_values(vs))
print("MRV                ->", m.select_unassigned_variable(True, False))
print("Degree only        ->", m.select_unassigned_variable(False, True))
print("MRV + Degree       ->", m.select_unassigned_variable(True, True))
assert str(m.select_unassigned_variable(False, False)) == "X1"
assert str(m.select_unassigned_variable(True, False)) == "X2"
assert str(m.select_unassigned_variable(False, True)) == "X1"
assert str(m.select_unassigned_variable(True, True)) == "X2"
vs[0].assign(3)
print("after X1=3 ->", "static:", m.select_static_order_variable(), "| degree:", m.degree_heuristic([vs[1], vs[2], vs[3]]))
print("--- 6) LCV: X1 in {1,2,3}, neighbours X2:{1,2}, X3:{1}")
vs = fresh([{1, 2, 3}, {1, 2}, {1}], lambda v: [myBinaryConstraint(v[0], v[1], "!="), myBinaryConstraint(v[0], v[2], "!=")])
print("static:", m.order_domain_values(vs[0], False), " LCV:", m.order_domain_values(vs[0], True))
assert m.order_domain_values(vs[0], True) == [3, 2, 1]

print("--- 7) plain DFS on a small CSP, and on Peaceful after node consistency")
vs = fresh([{1, 2}, {1, 2}, {1, 2, 3}], lambda v: [myAllDifferent(v)])
print("plain DFS:", m.plain_dfs(Dummy()), [v.value for v in vs], dict(m.stats))
assert [v.value for v in vs] == [1, 2, 3]

layout, board = load_layout("Peaceful")
r = run_csp("Peaceful", plain_dfs=True, timeout=5)
print("plain DFS from the GUI path on Peaceful (5 s limit):", {k: r[k] for k in ("success", "timed_out", "nodes", "backtracks")})

# rebuild the same CSP as Layout.mycsp_solve and apply node consistency first, then call plain_dfs
from myCSP.myVarArray import myVarArray
m.my_clear()
arr = myVarArray("sudoku", [9, 9], range(1, 10))
cons = [myUnaryConstraint(arr[r][c], layout.clues[r][c], "=") for r in range(9) for c in range(9) if layout.clues[r][c]]
cons += [myAllDifferent([arr[r][c] for c in range(9)]) for r in range(9)]
cons += [myAllDifferent([arr[r][c] for r in range(9)]) for c in range(9)]
cons += [myAllDifferent([arr[r][c] for r in range(br, br+3) for c in range(bc, bc+3)]) for br in range(0, 9, 3) for bc in range(0, 9, 3)]
m.reset_stats(); m.my_satisfy(cons)
assert m.node_consistency(Dummy())
res = m.plain_dfs(Dummy())
grid = [[arr[r][c].value for c in range(9)] for r in range(9)]
print("plain DFS after node consistency on Peaceful:", res, is_valid_solution(grid, layout.clues), dict(m.stats))
assert res and is_valid_solution(grid, layout.clues)
print("\nALL UNIT CHECKS PASSED")
