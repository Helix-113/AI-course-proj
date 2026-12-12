#!/bin/sh
# runs every experiment (about 40 minutes on 2 cores); results go to results/
cd "$(dirname "$0")"
python3 -I run_csp_matrix.py   > results/log_matrix.txt 2>&1
python3 -I run_plain_dfs.py    > results/log_plain.txt 2>&1
python3 -I run_mc.py           > results/log_mc.txt 2>&1
python3 -I run_csp_timing.py   > results/log_timing.txt 2>&1
python3 -I count_solutions.py  > results/log_count.txt 2>&1
python3 -I trajectory.py       > results/log_traj.txt 2>&1
echo finished > results/ALL_DONE
