"""What do node consistency and one full AC-3 pass already know before any search starts?"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
import myCSP.mycsp as m
from myCSP.myConstraint import myBinaryConstraint, myUnaryConstraint

class Dummy:
    def refresh_screen(self): pass

out = {}
for name in ALL_LAYOUTS:
    layout, board = load_layout(name)
    # build the CSP exactly like Layout.mycsp_solve does, but stop before my_solve
    from myCSP.myVarArray import myVarArray
    from myCSP.AllDifferent import myAllDifferent
    m.my_clear()
    arr = myVarArray("sudoku", [9, 9], range(1, 10))
    cons = [myUnaryConstraint(arr[r][c], layout.clues[r][c], "=") for r in range(9) for c in range(9) if layout.clues[r][c]]
    cons += [myAllDifferent([arr[r][c] for c in range(9)]) for r in range(9)]
    cons += [myAllDifferent([arr[r][c] for r in range(9)]) for c in range(9)]
    cons += [myAllDifferent([arr[r][c] for r in range(br, br + 3) for c in range(bc, bc + 3)]) for br in range(0, 9, 3) for bc in range(0, 9, 3)]
    m.reset_stats()
    m.my_satisfy(cons)
    n_bin = sum(1 for c in m.constraint_list if isinstance(c, myBinaryConstraint))
    n_un = sum(1 for c in m.constraint_list if isinstance(c, myUnaryConstraint))
    n_arcs = m.g.get_arcs().qsize()
    n_edges = sum(len(m.g.binary_graph[v]) for v in m.my_variables) // 2
    ok_nc = m.node_consistency(Dummy())
    nc_candidates = sum(len(v.remaining_domain) for v in m.my_variables)
    ok_ac = m.arc_consistency(Dummy())
    doms = [[sorted(arr[r][c].remaining_domain) for c in range(9)] for r in range(9)]
    singles = sum(1 for r in range(9) for c in range(9) if len(doms[r][c]) == 1)
    clues = sum(1 for r in range(9) for c in range(9) if layout.clues[r][c])
    out[name] = dict(unary=n_un, binary=n_bin, edges=n_edges, arcs=n_arcs, nc_ok=ok_nc, ac_ok=ok_ac,
                     clues=clues, singles_after_ac=singles, candidates_after_nc=nc_candidates,
                     candidates_after_ac=sum(len(d) for row in doms for d in row),
                     arc_checks=m.stats["arc_checks"], removed=m.stats["domain_values_removed"],
                     domains=doms if ok_ac else None)
    print(f"{name:17s} unary={n_un:2d} binary={n_bin} edges={n_edges} arcs={n_arcs} AC ok={ok_ac} "
          f"solved-by-AC={singles}/81 (clues {clues}) candidates {nc_candidates}->{out[name]['candidates_after_ac']} arc_checks={m.stats['arc_checks']}")
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "root_propagation.json"), "w"))
