import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); from harness import *
from levels import LEVELS
for lv in LEVELS:
    if lv.key == 'classic': continue
    t=time.time(); r = check_heuristic_full(lv)
    print(lv.key, r if r else 'state space too large', f'({time.time()-t:.1f}s)', flush=True)
