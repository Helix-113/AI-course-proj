import sys, time
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); from harness import *
from levels import LEVELS
rows=[]
print(f"{'Map':<10}{'Algo':<8}{'Success':<8}{'Steps':>6}{'Cost':>8}{'Expanded':>10}{'Repeat':>7}{'ms':>8}  validator")
for lv in LEVELS:
    for algo in ALGORITHMS:
        r = run(lv, algo)
        v = ''
        if r.found:
            ok, c, m = validate_plan(lv, r.actions)
            v = 'OK' if ok and abs(c-r.cost)<1e-9 else f'FAIL({m},{c})'
        print(f"{lv.key:<10}{algo:<8}{str(r.found):<8}{len(r.actions):>6}{r.cost:>8.2f}{r.expanded:>10}{r.repeated:>7}{r.elapsed_ms:>8.0f}  {v}  [{r.message}]")
        rows.append((lv.key,algo,r.found,len(r.actions),r.cost,r.expanded,r.repeated,round(r.elapsed_ms,1),r.message,v))
import csv
with open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'test_results', 'test_summary.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['map','algorithm','success','path_length','total_cost','expanded','repeated_expansions','runtime_ms','message','independent_validator']); w.writerows(rows)
