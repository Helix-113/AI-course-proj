# خلاصه نتایج تست (تولیدشده خودکار از test_summary.csv)

همهٔ اعداد از اجرای واقعی `tests/run_public.py` روی ده نقشه عمومی هستند. ستون Validator نتیجهٔ بازپخش مستقل پلن با `get_successors` است. زمان اجرا (ms) به بار سیستم وابسته است و بین اجراها اندکی نوسان دارد.

| Map | Algorithm | Success | Path Length | Total Cost | Expanded | Repeated | Runtime (ms) | Validator |
|---|---|---|---|---|---|---|---|---|
| warmup | BFS | True | 8 | 8.00 | 18 | 0 | 0.5 | OK |
| warmup | DFS | True | 14 | 14.00 | 14 | 0 | 0.3 | OK |
| warmup | UCS | True | 8 | 8.00 | 21 | 0 | 0.4 | OK |
| warmup | Greedy | True | 8 | 8.00 | 8 | 0 | 0.4 | OK |
| warmup | A* | True | 8 | 8.00 | 8 | 0 | 0.4 | OK |
| room | BFS | True | 10 | 10.00 | 58 | 0 | 1.2 | OK |
| room | DFS | True | 44 | 44.00 | 44 | 0 | 0.9 | OK |
| room | UCS | True | 10 | 10.00 | 66 | 0 | 1.3 | OK |
| room | Greedy | True | 10 | 10.00 | 10 | 0 | 0.6 | OK |
| room | A* | True | 10 | 10.00 | 10 | 0 | 0.6 | OK |
| costs | BFS | True | 9 | 25.00 | 22 | 0 | 0.3 | OK |
| costs | DFS | True | 9 | 25.00 | 9 | 0 | 0.2 | OK |
| costs | UCS | True | 15 | 15.00 | 32 | 0 | 0.5 | OK |
| costs | Greedy | True | 15 | 15.00 | 15 | 0 | 0.4 | OK |
| costs | A* | True | 15 | 15.00 | 15 | 0 | 0.5 | OK |
| heuristic | BFS | True | 16 | 36.00 | 149 | 0 | 2.6 | OK |
| heuristic | DFS | True | 92 | 172.00 | 92 | 0 | 1.9 | OK |
| heuristic | UCS | True | 18 | 18.00 | 167 | 0 | 3.2 | OK |
| heuristic | Greedy | True | 16 | 36.00 | 16 | 0 | 1.4 | OK |
| heuristic | A* | True | 18 | 18.00 | 18 | 0 | 1.4 | OK |
| patrol | BFS | True | 19 | 19.00 | 116 | 0 | 2.7 | OK |
| patrol | DFS | True | 19 | 19.00 | 19 | 0 | 0.3 | OK |
| patrol | UCS | True | 19 | 19.00 | 123 | 0 | 1.7 | OK |
| patrol | Greedy | True | 19 | 19.00 | 41 | 0 | 1.3 | OK |
| patrol | A* | True | 19 | 19.00 | 69 | 0 | 1.3 | OK |
| fruits | BFS | True | 19 | 23.00 | 172 | 0 | 2.9 | OK |
| fruits | DFS | True | 45 | 50.00 | 45 | 0 | 0.8 | OK |
| fruits | UCS | True | 19 | 23.00 | 188 | 0 | 3.8 | OK |
| fruits | Greedy | True | 19 | 23.00 | 23 | 0 | 1.7 | OK |
| fruits | A* | True | 19 | 23.00 | 41 | 0 | 1.4 | OK |
| poison | BFS | True | 13 | 25.00 | 68 | 0 | 1.0 | OK |
| poison | DFS | True | 13 | 25.00 | 13 | 0 | 0.4 | OK |
| poison | UCS | True | 15 | 23.00 | 80 | 0 | 1.2 | OK |
| poison | Greedy | True | 13 | 25.00 | 13 | 0 | 0.5 | OK |
| poison | A* | True | 15 | 23.00 | 35 | 0 | 1.0 | OK |
| discount | BFS | True | 14 | 14.00 | 208 | 0 | 2.8 | OK |
| discount | DFS | True | 40 | 58.50 | 59 | 0 | 1.0 | OK |
| discount | UCS | True | 14 | 14.00 | 176 | 0 | 2.7 | OK |
| discount | Greedy | True | 14 | 14.00 | 14 | 0 | 0.6 | OK |
| discount | A* | True | 14 | 14.00 | 18 | 0 | 0.7 | OK |
| nosol | BFS | False | 0 | 0.00 | 68 | 0 | 1.0 | — (No plan found) |
| nosol | DFS | False | 0 | 0.00 | 68 | 0 | 1.1 | — (No plan found) |
| nosol | UCS | False | 0 | 0.00 | 68 | 0 | 1.2 | — (No plan found) |
| nosol | Greedy | False | 0 | 0.00 | 68 | 0 | 1.5 | — (No plan found) |
| nosol | A* | False | 0 | 0.00 | 68 | 0 | 1.9 | — (No plan found) |
| classic | BFS | True | 68 | 94.50 | 161079 | 0 | 2575.5 | OK |
| classic | DFS | True | 3270 | 4294.50 | 4038 | 0 | 76.4 | OK |
| classic | UCS | True | 70 | 80.50 | 152892 | 0 | 3058.8 | OK |
| classic | Greedy | True | 70 | 80.50 | 119 | 0 | 7.2 | OK |
| classic | A* | True | 70 | 80.50 | 2089 | 0 | 50.2 | OK |
