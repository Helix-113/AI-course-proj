"""How many solutions does every layout have?  (plain bitmask backtracking with MRV, counting stops at a cap)

This is NOT part of the project solution; it is only used to explain one observation in the report:
the CSP gave different (but valid) answers on `Extremely Hard` for different heuristic settings,
so that puzzle has more than one solution."""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import load_layout, ALL_LAYOUTS

def count(clues, cap, limit_s):
    rows = [0] * 9; cols = [0] * 9; boxes = [0] * 9
    grid = [row[:] for row in clues]
    for r in range(9):
        for c in range(9):
            v = grid[r][c]
            if v:
                b = 1 << v
                if rows[r] & b or cols[c] & b or boxes[3 * (r // 3) + c // 3] & b:
                    return 0, False
                rows[r] |= b; cols[c] |= b; boxes[3 * (r // 3) + c // 3] |= b
    empty = [(r, c) for r in range(9) for c in range(9) if grid[r][c] == 0]
    t0 = time.time()
    found = 0
    done = True

    def rec(empty):
        nonlocal found, done
        if found >= cap or time.time() - t0 > limit_s:
            if found < cap:
                done = False
            return
        if not empty:
            found += 1
            return
        best = None; bm = None
        for i, (r, c) in enumerate(empty):
            m = ~(rows[r] | cols[c] | boxes[3 * (r // 3) + c // 3]) & 0x3FE
            k = bin(m).count("1")
            if best is None or k < best[0]:
                best = (k, i, m)
                if k <= 1:
                    break
        k, i, m = best
        if k == 0:
            return
        r, c = empty[i]
        rest = empty[:i] + empty[i + 1:]
        b = 3 * (r // 3) + c // 3
        while m:
            bit = m & -m
            m ^= bit
            rows[r] |= bit; cols[c] |= bit; boxes[b] |= bit
            rec(rest)
            rows[r] ^= bit; cols[c] ^= bit; boxes[b] ^= bit
            if found >= cap:
                return

    rec(empty)
    return found, done and found < cap

if __name__ == "__main__":
    out = {}
    for name in ALL_LAYOUTS:
        layout, _ = load_layout(name)
        n, exact = count(layout.clues, cap=20000, limit_s=60)
        out[name] = dict(solutions=n, exact=exact, capped=(n >= 20000))
        print(name, out[name], flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "solution_counts.json"), "w"), indent=1)
