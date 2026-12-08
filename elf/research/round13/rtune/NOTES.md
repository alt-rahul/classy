# Round 13 rtune - tuning the walk for random-like programs (8 Dec)

Verdict: PROMISING (section 9) - `--cycles 2` passes the 1.4x rule at 60-s runs (1.41x screen, 1.60x on fresh
seeds) but was not shown at a longer run (0.91x at 120 s with 30-s cycles) and costs pure programs (0.81x). Everything below is measured with CPU-second budgets (`--cpu`),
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
| rand control, 120 CPU-s | 20 x 2 | 1, 2 | 13 / 26 | 29 (20 / 39) |
| pure 141-143 long (pm), 60 s | 4 x 2 | 1, 2 | 27 / 24 (of 68) | 383 |
| pure 20 Nov control (p20), 60 s | 6 x 2 | 1, 2 | 40 / 40 (of 65) | 400 |
- 120 s vs 60 s: 39 vs 20 recovered for 2x the CPU (bootstrap ratio 1.95, 5-95% 1.31-3.53), so the rate per CPU-h is
  flat from 60 to 120 s (30 vs 29); 24 of the 39 came from 0201 / 0936 / 0747, and 0380 / 0969 moved only at 120 s.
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

## 5. Screen on the movers (6 puzzles x 60 CPU-s per run, fresh seeds; src/table.py)
Same CPU per run in every arm (60 CPU-s). Rule used to save CPU: a second seed only for arms whose first seed reached
>= 11 (stock seeds 3/4 then gave 11 and 8); stock got a third seed (16) at the end, which lowered every ratio.
| arm | change | seeds | recovered per seed | total | runs | per CPU-h | vs stock |
|---|---|---|---|---|---|---|---|
| st | stock (production args) | 3,4,5 | 11 / 8 / 16 | 35 | 18 | 117 | 1.00 |
| c3 | pu0 0.0067 pu1 0.00017 (3x colder) | 3,4 | 8 / 11 | 19 | 12 | 95 | 0.81 |
| h3 | pu0 0.06 pu1 0.0015 (3x hotter) | 3,4 | 6 / 13 | 19 | 12 | 95 | 0.81 |
| ce | pu1 0.00005 (cold end) | 3 | 9 | 9 | 6 | 90 | 0.77 |
| cap1 | --cap 1 | 3 | 6 | 6 | 6 | 60 | 0.51 |
| cap0 | --cap 0 | 3 | 10 | 10 | 6 | 100 | 0.86 |
| rb03 | --rb 0.3 | 3 | 5 | 5 | 6 | 50 | 0.43 |
| rbev4 | --rbev 4 (rebuild every 4 it.) | 3 | 7 | 7 | 6 | 70 | 0.60 |
| deep1 | --deep 1.0 | 3 | 7 | 7 | 6 | 70 | 0.60 |
| pfl5 | --pfloor 0.005 (accept agent) | 3,4 | 15 / 13 | 28 | 12 | 140 | 1.20 |
| big3 | --big 0.3 (large candidates) | 3 | 6 | 6 | 6 | 60 | 0.51 |
| rbnt | --rbnt 1 (rebuild never on targets) | 3 | 8 | 8 | 6 | 80 | 0.69 |
| cyc2 | --cycles 2 (30-s cycles) | 3,4 | 19 / 14 | 33 | 12 | 165 | 1.41 |
| cyc4 | --cycles 4 (15-s cycles) | 3 | 9 | 9 | 6 | 90 | 0.77 |
| spare | tw_spare --spare 40 --shrink 0.3 | 3 | 0 | 0 | 6 | 0 | 0.00 |
| rex | tw_rex tasks args (6 replicas) | 3 | 8 | 8 | 6 | 80 | 0.69 |

- Schedule: 3x colder, 3x hotter, 10x colder end: all at or below stock. The yield is insensitive to temperature over a
  9x range (c3 and h3 both 19 in 12 runs).
- Rebuild / deep share: the natural share (~50% of CPU in rebuild, 20% in the deep step) is best: less (`--rb 0.3`, 30%)
  0.43x, more (`--rbev 4`, 77%; `--deep 1.0`) 0.60x.
- cap (rebuild +1 allowance): cap 0 removes the +2 freeze but not the yield (0.86x); cap 1 0.51x (1 seed).
- Engines: tw_spare (`--spare 40 --shrink 0.3`) 0 of 6 runs at 60 s; tw_rex (tasks args) 0.69x. Both are long-run
  designs (600 / 1800 s), but neither shows anything here.
- accept agent's `--pfloor 0.005`: 1.20x (15 / 13; driven by 0936, bootstrap 90% interval 0.57-3.7). Not confirmed.
- Engine changes from the diagnosis: rebuild never on targets (`--rbnt 1`) 0.69x; large-value candidates (`--big 0.3`)
  0.51x. `--chk` was not screened: register-check rollbacks are 0.2-1.6 per run and check time < 0.3 s per run
  (`back`, `schedT` in the verbose line), so it cannot matter here.
- Restarts of the schedule (existing `--cycles`): 2 cycles of 30 s 1.41x (19 / 14); 4 cycles of 15 s 0.77x (1 seed).

## 6. Confirmation of `--cycles 2` on the full control, fresh seeds (60 CPU-s per puzzle, seeds 7 and 8)
| | seed | recovered | improved runs | per CPU-h |
|---|---|---|---|---|
| stock (b60) | 1 / 2 | 13 / 7 | 5 / 4 | 39 / 21 (30) |
| --cycles 2 | 7 / 8 | 14 / 18 | 6 / 5 | 42 / 54 (48) |
- Ratio 1.60 (32 vs 20); bootstrap over the 20 puzzles (src/boot.py): 5% bound 1.21, median 1.58, P(ratio <= 1) = 0.016.
  6 puzzles better, 2 worse (by 1 each), 12 tied at 0. Cycles also moved two puzzles that stock never moved (0585, 0969).
  The smallest cycles seed (14) is above the largest stock seed (13).
- Combined with the screen (1.41x, movers, 3 stock seeds): log-ratio inverse-variance mean 1.49x, Poisson 95% interval
  1.04-2.14 (overdispersion widens it).
- Where the gain comes from (new bests per quarter, 60-s runs): stock Q0-Q3 = 6 / 8 / 3 / 3 on the full control (77% in
  the first half over all stock runs); cycles 11 / 13 / 4 / 4: the first 30-s cycle alone finds more (24) than a whole
  60-s stock run (20), and the second cycle adds 8. A 30-s anneal descends this program size more efficiently than a
  60-s one, whose second half sits frozen at +2..+3; 15-s cycles are too short (0.77x).

## 7. Does it hold for longer runs? (movers, 120 CPU-s per run, seeds 1 and 2)
| arm | recovered per seed | total | per CPU-h |
|---|---|---|---|
| stock 120 s (b120, movers subset) | 12 / 21 | 33 | 82 |
| --cycles 4 (30-s cycles) 120 s | 14 / 16 | 30 | 75 |
- Ratio 0.91 (bootstrap over the 6 puzzles 5-95% 0.47-1.43; 3 better, 2 worse, 1 tied). Chaining four 30-s cycles in a
  120-s run did not repeat the 60-s gain. Caveat: the movers were picked from the 60-s seeds 1-2 and these runs reuse
  seeds 1-2, so this comparison has less power than section 6. `--cycles 2` at 120 s (60-s cycles) and any length above
  120 s were not measured (budget).

## 8. Pure check (20 Nov pure control p20, 6 puzzles x 60 CPU-s, seeds 1 and 2)
| arm | recovered per seed | total | per CPU-h |
|---|---|---|---|
| stock | 40 / 40 | 80 | 400 |
| --cycles 2 | 40 / 25 | 65 | 325 |
- Ratio 0.81 (bootstrap 95% upper bound 1.03). Pure programs keep descending through the second half of a 60-s run, so
  the restart costs them. Use cycles on random-like queues only.

## 9. Verdict: PROMISING (passes the rule at 60-s runs only)
- `--cycles 2` (the existing flag: restart the production schedule from the best set at mid-run) is the only arm >= 1.2x:
  1.41x on the movers screen (19 / 14 against stock 11 / 8 / 16) and 1.60x on the full control on fresh seeds (14 / 18
  against 13 / 7; bootstrap 5% bound 1.21, P(<= 1) 0.016). Combined 1.49x (Poisson 95% 1.04-2.14). By the brief's rule
  that is a PASS at 60-s runs.
- Against it: (a) four 30-s cycles in a 120-s run gave 0.91x (section 7), so the gain is not "30-s cycles" in general and
  the fleet's 900-s tasks are unmeasured; (b) it costs pure programs 0.81x; (c) seed noise is 2x and 14 of 20 control
  puzzles never move in 60 s, so every ratio here rests on 6-8 puzzles; (d) the control starts from 20 Nov programs
  (5-25 slack), not the frontier.
- Everything else is <= 1.20x: schedule temperature (0.77-0.81x), cap (0.51-0.86x), rebuild / deep share (0.43-0.60x),
  large candidates (0.51x), rebuild never on targets (0.69x), tw_spare (0x), tw_rex (0.69x), accept agent's --pfloor
  0.005 (1.20x, 90% interval 0.57-3.7, not confirmed).
- Diagnosis summary: random-like programs are not slower because of the proposal mix or the acceptance rule; there are
  2x fewer downhill moves near the best level per proposal, 1.5-2x fewer proposals per CPU-s and a rebuild move that
  succeeds 2-3.5x less often per build (S1(K) 1.6-2.5x larger), so 3-5x fewer near-best descents per CPU-s. 77% of the
  new bests come in the first half of a run; the second half sits at +2..+3 (rebuild's +1 allowance), which is why a
  mid-run restart helps.

## 10. Fleet config (fleet/mid_rand_profile.json; not applied, kaggle/ untouched)
- Engine entry `tw_cyc`: the shipped triwalk binary (no code change), production args + `--cycles 2`, `secs` 60, no queues
  of its own. Point `mid_rand` at it and drop `mid_rand.secs` so the queue takes the engine's 60 s (queues.py:
  `br.get('secs', secs_of(br['engine']))`). This is the configuration that was measured.
- Run it as an A/B, not a switch: one profile (or one fleet) with `mid_rand.engine = tw_cyc`, the other left on
  `tw_anneal` at 900 s, compared on recovered per CPU-h of the `tw_*@mid_rand` arm. Keep it off `big_rand`, `hot_rand`
  and every pure queue (0.81x on pure; 200+ and 900-s lengths unmeasured).
- Side effect to know: mid_rand gives each puzzle at most one task per kernel, so at 60 s the queue spends ~1/15 of what
  it does at 900 s (eligible puzzles x 60 s) and the rest of its 0.15 share falls through to the later queues.
- Unmeasured alternative for the 900-s task length: `--cycles 15` (60-s cycles). The optional patch
  `patches/triwalk_cyclen.patch` adds `--cyclen S` (cycles = round(time / S)) so that runs cut short at the end of a kernel
  keep their cycle length; it compiles and changes nothing unless the flag is given. Test before use.

## 11. CPU, found programs, files
- CPU: 20,883 CPU-s of engine jobs (5.80 CPU-h) + ~0.06 CPU-h of identity tests = ~5.86 of the 6 CPU-h budget.
- Found: none. src/valblocks.py validated all 210 program blocks the runs printed with src/validate.run: 0 invalid, 0 strictly
  shorter than today's store (the control starts from 20 Nov programs). found/ is empty.
- Files: NOTES.md; control.json, inventory.json, in/ (inputs); src/ (twr.cpp diag engine, triwalk / twspare / tw_rex_fast
  copies, runq.py, summ.py, diag.py, exc.py, mq.py, table.py, boot.py, cpu.py, valblocks.py, inv.py, mk_ctl.py);
  jobs_base.txt; fleet/mid_rand_profile.json; patches/triwalk_cyclen.patch; out/, bin/, logs/ (ignored).
