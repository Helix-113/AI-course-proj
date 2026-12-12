"""Scalability on larger random maps (up to 16 targets). Analysis only."""
import sys, os, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import *
from levels import Level, patrol
def big(seed, W, H, npel, nfr, ghosts):
    rng = random.Random(seed)
    g = [['#' if x in (0, W-1) or y in (0, H-1) else '.' for x in range(W)] for y in range(H)]
    inner = [(x, y) for y in range(1, H-1) for x in range(1, W-1)]
    for p in inner:
        if rng.random() < .12: g[p[1]][p[0]] = '#'
    free = [p for p in inner if g[p[1]][p[0]] == '.']; rng.shuffle(free)
    def put(ch, k=1):
        for _ in range(k): x, y = free.pop(); g[y][x] = ch
    put('S'); put('C'); put('F', npel); put('R', nfr); put('~', 6); put('X', 2); put('A', 1); put('D', 1); put('P', 2)
    lay = [''.join(r) for r in g]
    reqs = [rng.randint(0, npel) for _ in range(sum(r.count('R') for r in lay))]
    paths = []
    for _ in range(ghosts):
        for _t in range(50):
            y = rng.randint(1, H-2); x0 = rng.randint(1, W-4); seg = [(x0+i, y) for i in range(3)]
            if all(lay[s[1]][s[0]] == '.' for s in seg): paths.append(patrol(seg, rng.randint(0, 3))); break
    return Level(key=f'big{seed}', title='', aspect='', hint='', layout=lay, ghost_paths=paths, fruit_requirements=reqs, node_limit=400_000)
print(f"{'seed':<5}{'size':<8}{'targets':<8}{'algo':<8}{'result':<22}{'cost':>8}{'expanded':>10}{'ms':>8}")
for seed, (W, H, p, f, gh) in enumerate([(12,10,4,3,1), (15,12,6,4,1), (15,12,8,4,2), (18,14,9,5,2), (18,14,10,6,2)]):
    lv = big(seed, W, H, p, f, gh)
    for a in ('UCS', 'A*', 'Greedy'):
        r = run(lv, a); v = ''
        if r.found:
            ok, c, _ = validate_plan(lv, r.actions); v = '' if ok else ' INVALID'
        print(f"{seed:<5}{W}x{H:<5}{p+f:<8}{a:<8}{r.message+v:<22}{r.cost:>8.1f}{r.expanded:>10}{r.elapsed_ms:>8.0f}", flush=True)
