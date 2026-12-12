"""Stress test on random maps (stand-ins for hidden maps). Does not touch levels.py."""
import random, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); from harness import *
from levels import Level, patrol

def make_level(rng, idx):
    W, H = rng.randint(5, 8), rng.randint(4, 7)
    grid = [['#' if (x in (0, W-1) or y in (0, H-1)) else '.' for x in range(W)] for y in range(H)]
    inner = [(x, y) for y in range(1, H-1) for x in range(1, W-1)]
    for p in inner:
        if rng.random() < 0.18: grid[p[1]][p[0]] = '#'
    free = [p for p in inner if grid[p[1]][p[0]] == '.']
    if len(free) < 12: return None
    rng.shuffle(free)
    def put(ch, k=1):
        for _ in range(k):
            if not free: return
            x, y = free.pop(); grid[y][x] = ch
    if len(free) < 6: return None
    put('S'); put('C')
    npel = rng.randint(0, 3); nfr = rng.randint(0, 3)
    put('F', npel); put('R', nfr)
    for ch, pr in (('~', .5), ('X', .5), ('A', .4), ('D', .5)):
        if rng.random() < pr: put(ch, rng.randint(1, 2) if ch in '~X' else 1)
    if rng.random() < .4: put('P', rng.choice([2, 3]))
    layout = [''.join(r) for r in grid]
    # fruits numbered in reading order
    nfruit = sum(r.count('R') for r in layout)
    reqs = [rng.randint(0, npel + (1 if rng.random() < .1 else 0)) for _ in range(nfruit)]
    # ghosts on straight free segments
    paths = []
    for _ in range(rng.choice([0, 0, 1, 1, 2])):
        for _try in range(30):
            y = rng.randint(1, H-2); x0 = rng.randint(1, W-3); L = rng.randint(2, 4)
            seg = [(x0 + i, y) for i in range(L)]
            if all(0 < s[0] < W-1 and layout[s[1]][s[0]] == '.' for s in seg):
                paths.append(patrol(seg, rng.randint(0, 2*(L-1)-1))); break
    return Level(key=f'rnd{idx}', title='r', aspect='', hint='', layout=layout, ghost_paths=paths,
                 fruit_requirements=reqs, node_limit=2_000_000)

def main(n, seed):
    rng = random.Random(seed); stats = dict(maps=0, skipped=0, solvable=0, unsolvable=0, h_viol=0, algo_viol=0)
    ex = []
    i = 0
    while stats['maps'] < n:
        i += 1
        lv = make_level(rng, i)
        if lv is None: continue
        try: world, edges = full_graph(lv, cap=60_000)
        except Exception as e: print('gen error', e); continue
        if edges is None: stats['skipped'] += 1; continue
        stats['maps'] += 1
        r = check_heuristic_full(lv)
        if r['admissible_viol'] or r['consistency_viol'] or r['neg'] or r['goal']:
            stats['h_viol'] += 1; ex.append((lv.key, lv.layout, r)); continue
        res = {a: run(lv, a) for a in ALGORITHMS}
        ucs, ast = res['UCS'], res['A*']
        solv = r['opt_start'] < float('inf')
        stats['solvable' if solv else 'unsolvable'] += 1
        bad = []
        for a, rr in res.items():
            if rr.repeated: bad.append(f'{a} repeated={rr.repeated}')
            if rr.found != solv: bad.append(f'{a} found={rr.found} expected {solv} ({rr.message})')
            if rr.found:
                ok, c, m = validate_plan(lv, rr.actions)
                if not ok or abs(c - rr.cost) > 1e-9: bad.append(f'{a} invalid plan {m}')
        if solv:
            if abs(ucs.cost - r['opt_start']) > 1e-9: bad.append(f'UCS cost {ucs.cost} != opt {r["opt_start"]}')
            if abs(ast.cost - r['opt_start']) > 1e-9: bad.append(f'A* cost {ast.cost} != opt {r["opt_start"]}')
            if ast.expanded > ucs.expanded: bad.append(f'A* expanded {ast.expanded} > UCS {ucs.expanded}')
            if len(res['BFS'].actions) > min(len(res[a].actions) for a in res if res[a].found): bad.append('BFS not shortest in steps')
            for a in ('BFS','DFS','Greedy'):
                if res[a].found and res[a].cost < r['opt_start'] - 1e-9: bad.append(f'{a} cheaper than optimum?!')
        if bad: stats['algo_viol'] += 1; ex.append((lv.key, lv.layout, bad))
    print(stats)
    for e in ex[:5]: print(e)
if __name__ == '__main__':
    if len(sys.argv) > 3:
        search._EXACT_TOUR_LIMIT = int(sys.argv[3])  # test-only: force MST fallback / mixed regime
    print('exact tour limit =', search._EXACT_TOUR_LIMIT)
    main(int(sys.argv[1]), int(sys.argv[2]))
