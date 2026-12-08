# Round 13 rtune - tuning the walk for random-like programs (8 Dec)

(work in progress; final verdict at the bottom)

## Control (src/inv.py -> inventory.json, src/mk_ctl.py -> control.json, in/)
- Random-like puzzles (kaggle/queues.pclass == 'rand') whose store program today is 110-199 long and whose 20 Nov store
  program (git 531da57) is valid and 5-25 longer: 276 eligible. 5 sampled per band of today's length (110-139, 140-159,
  160-179, 180-199), random.seed(2026): 20 puzzles, 20 Nov programs 147-219 long (today 134-196), slack 6-24, total 278.
- 0003 0115 0119 0158 0201 0251 0380 0513 0531 0585 0628 0634 0685 0712 0745 0747 0900 0936 0969 0991.
- Pure comparison sets: `pm` = the only 4 pure puzzles whose 20 Nov program is 140-175 long with 5-25 slack
  (0182 0185 0488 0714; 141-143 long, slack 68); `p20` = 6 puzzles of the 20 Nov pure control (0071 0385 0686 0778 0831
  0895, research/round10/learn/in20/).

## Engine (src/twr.cpp -> bin/twr*, git-ignored)
Copy of kaggle/engines/tri/triwalk.cpp (round 12 speed + regcheck patches) with flags that are off by default:
`--diag` (counters: time / proposals / swaps / ups / rebuilds / downs per excess = cost - best, per quarter of the run,
rebuild success by kind of x, new bests by move type), `--ev` (line per new best), `--pfloor`, `--chk N`, `--chkiters`,
`--rbtgt p`, `--rbnt p`. Identity: with a counter clock (-DFAKECLOCK) stock and twr (flags off, and with --diag) give
byte-identical stdout and summary lines (scored_0513). bin/twr..twr6 differ only in counters (same search).
Harness: src/runq.py (<= 2 processes, nice 15, --cpu budgets, CPU from wait4), src/summ.py, src/diag.py, src/exc.py,
src/mq.py, src/addarm.py, src/cpu.py. Jobs: jobs_base.txt; outputs out/ (ignored).
