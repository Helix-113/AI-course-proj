"""Tiny demo for the report: a case where AC-3 sees the failure but forward checking does not (yet)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
import myCSP.mycsp as m
from myCSP.myVariable import myVariable
from myCSP.AllDifferent import myAllDifferent

class Dummy:
    def refresh_screen(self): pass

def build():
    m.my_clear()
    A, B, C = myVariable("A", {1, 2, 3}), myVariable("B", {1, 2}), myVariable("C", {2})
    m.reset_stats(); m.my_satisfy([myAllDifferent([A, B, C])])
    return A, B, C

# 1) forward checking after A = 1
A, B, C = build()
A.assign(1); m.set_doms_to_values()
fc = m.forward_checking(A, Dummy())
print("FC after A=1      ->", fc, {v.name: sorted(v.remaining_domain) for v in (A, B, C)})
# 2) AC-3 on the same state
ac = m.arc_consistency(Dummy())
print("AC-3 on that state ->", ac, {v.name: sorted(v.remaining_domain) for v in (A, B, C)})
# 3) AC-3 alone from the beginning (before any assignment)
A, B, C = build()
ac = m.arc_consistency(Dummy())
print("AC-3 at the start  ->", ac, {v.name: sorted(v.remaining_domain) for v in (A, B, C)}, dict(m.stats))
