# Round 13 rtune - tuning the walk for random-like programs (8 Dec)

Verdict: see the end (filled in after the last runs). Everything below is measured with CPU-second budgets (`--cpu`),
at most 2 engine processes, nice 15.

## 1. Control (src/inv.py -> inventory.json, src/mk_ctl.py -> control.json, in/)
- Random-like puzzles (kaggle/queues.pclass == 'rand') whose store program today is 110-199 long and whose 20 Nov store
  program (git 531da57) is valid and 5-25 longer: 276 eligible. 5 sampled per band of today's length (110-139, 140-159,
  160-179, 180-199), random.seed(2026): 20 puzzles, 20 Nov programs 147-219 long (today 134-196), slack 6-24, total 278.
  0003 0115 0119 0158 0201 0251 0380 0513 0531 0585 0628 0634 0685 0712 0745 0747 0900 0936 0969 0991.
- Pure comparison sets: `pm` = the only 4 pure puzzles whose 20 Nov program is 140-175 long with 5-25 slack
  (0182 0185 0488 0714; 141-143 long, slack 68: the closest pure match in length); `p20` = 6 puzzles of the 20 Nov pure
  control (0071 0385 0686 0778 0831 0895, research/round10/learn/in20/; 142 is the 12-puzzle total, these 6 hold 65).

## 2. Engine and harness
- `src/twr.cpp` = kaggle/engines/tri/triwalk.cpp (round 12 speed + regcheck patches) plus flags that are all off by
  default: `--diag` (counters: time / proposals / swaps / ups / rebuilds / downs per excess = cost - best, per quarter of
  the run (Q, M lines), rebuild success by kind of the rebuilt value x, new bests by move type), `--ev` (line per new
  best), and search variants `--pfloor f`, `--chk N`, `--chkiters I`, `--rbtgt p`, `--rbnt p`, `--up1p q`, `--rbev N`.
  Identity: with a counter clock (-DFAKECLOCK) stock and twr (flags off, and with --diag) give byte-identical stdout and
  summary lines (scored_0513). bin/twr .. twr7 differ only in counters / added flags (same search when flags are off).
- Harness: `src/runq.py` (queue, <= 2 processes, nice 15, --cpu, CPU from wait4), `src/summ.py` (recovered = start -
  final best per run), `src/diag.py`, `src/exc.py`, `src/mq.py` (diagnostics), `src/table.py` (screen table),
  `src/boot.py` (bootstrap over puzzles), `src/cpu.py`. Jobs: `jobs_base.txt`; outputs `out/` (ignored).
- twspare / tw_rex: unmodified copies of kaggle/engines/tri/twspare.cpp, tw_rex_fast.cpp (src/, bin/).

## 3. Baseline (stock = production args `--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005`)
| set | runs | seeds | recovered per seed | per CPU-h |
|---|---|---|---|---|
| rand control, 60 CPU-s | 20 x 2 | 1, 2 | 13 / 7 (of 278 slack) | 30 (39 / 21) |
| rand control, 120 CPU-s | 20 x 2 | 1, 2 | (below) | |
| pure 141-143 long (pm), 60 s | 4 x 2 | 1, 2 | 27 / 24 (of 68) | 383 |
| pure 20 Nov control (p20), 60 s | 6 x 2 | 1, 2 | 40 / 40 (of 65) | 400 |
- Seed noise on the rand control: 13 vs 7 (2x between seeds); 0201 alone gave 7 in seed 1 and 0 in seed 2. 14 of the
  20 puzzles never moved in either seed. Same order as round 13 t_size (40 per CPU-h).
- Class at equal length: pure programs of 141-143 values recover 383 per CPU-h against 30 for random-like 147-219: a
  ~12x factor that is not size.
- Screening control ("movers"): the 6 puzzles that moved in stock seeds 1-2 (0003 0201 0712 0745 0747 0936; all 20
  events). Every arm and stock were run there on fresh seeds (3, 4, 5), so the selection does not bias the comparison;
  stock gives ~9.5 instructions per 6 x 60 s (95 per CPU-h), 3.3x the power per CPU of the full control.

## 4. Diagnosis: why random-like descends slower (src/diag.py, exc.py, mq.py on the stock runs)
| | rand (b60, 40 runs) | pure pm (8) | pure p20 (12) |
|---|---|---|---|
| program values (K in rebuild) | 177 | 137 | 105 |
| swap proposals per CPU-s | 69k | 106k | 139k |
| swap accepted / proposal; up-moves / proposal | 0.069; 0.0046 | 0.058; 0.0045 | 0.065; 0.0045 |
| down-moves / proposal at excess 1 / 2 | 0.00025 / 0.00048 | 0.00047 / 0.00078 | 0.00050 / 0.00103 |
| down-moves per CPU-s at excess 1 / 2 | 15 / 34 | 47 / 89 | 74 / 150 |
| time at excess 0 / 1 / 2 | 0.4% / 2.7% / 14% | 1.5% / 8.9% / 28% | 3.5% / 13% / 29% |
| S1(K) size; rebuild re-derivations found per S1 build | 37.5k; 13% | 23.8k; 26% | 14.7k; 46% |
| rebuild accepted per CPU-s | 109 | 278 | 424 |
| CPU in rebuild / deep step | 31.6 s / 12.0 s of 60 | 26.0 / 7.2 | 19.9 / 4.9 |
| new bests: swap / rebuild / deep | 18 / 2 / 0 | 42 / 6 / 3 | 72 / 5 / 3 |
(excess-1/2 down rates for rand from the twr3+ stock runs on the movers, 12 runs; down = accepted move with net < 0.)
- Proposal mix and acceptance per proposal are the same in both classes; what differs is (a) the density of downhill
  moves near the best level: 2x fewer per proposal at excess 1-2, (b) 1.5-2x fewer proposals per CPU-s (bigger
  programs), so 3-5x fewer near-best downs per CPU-s, and (c) the rebuild move: S1(K) is 1.6-2.5x larger and finds a
  re-derivation 2-3.5x less often per build, 2.5-4x fewer accepted rebuilds per CPU-s. The walk therefore sits higher:
  mean excess ~5 vs ~3, 3% of the time within +1 of the best vs 10-17%.
- Rebuild by kind of x (twr4+, 9 stock runs): targets are 18% of rebuild calls but 58% of S1 builds (their private
  chains free >= 2 values), with 0.0052 downs per build against 0.026 for non-target x. Steering rebuilds away from
  targets (`--rbnt 1`) did not help (0.84x): the target re-derivations, though mostly neutral, are part of what moves.
- Time course (per quarter of a 60-s run, pooled stock runs b60 s1-2 + movers s3-4): new bests Q0 15, Q1 15, Q2 6, Q3 3:
  77% of the gains come in the first half. In the cold half the walk freezes at +2..+3 (stock Q3 on the movers: 35% of the time
  at +2, mean excess 3.3, 0% at the best level). The freeze does not depend on temperature: 3x colder, 3x hotter and a 10x
  colder end (pu1 5e-5) all leave Q3 at +2 (mean 2.1-2.4 when colder). Its cause is the rebuild move's
  temperature-free +1 allowance (`cap` 2: at cost <= best + 1 a rebuild may add one value): with `--cap 0` the walk reaches
  the best level (Q3: 24% at excess 0, 31% at +1) but finds no more bests (10 vs 9.5). So the cold half is spent at or
  near the best level of a basin that has no shorter neighbour, on random-like programs much more than on pure ones.
- Candidate generation: swap candidates have 2.14 relations on average in both classes (each proposal re-routes one
  value); the deep step is hit on 20% of tries but contributes 0 of 20 new bests; biasing proposals to large values
  (`--big 0.3`) lost (0.63x). Nothing points to a missing candidate family; it points to the run's second half.

## 5. Screen on the movers (6 puzzles x 60 CPU-s, fresh seeds; src/table.py)
(table and confirmation filled in below)
