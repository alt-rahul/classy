# round 12 regcheck: false negatives of triwalk's cheap 48-register check

(final, 7 Dec; verdict and files at the bottom)

## Setup
- `tw_rc.cpp`: copy of kaggle/engines/tri/triwalk.cpp (round 12 speed patches) with instrumentation and variant options, all
  off by default (default = stock behaviour). `--dump FILE` writes one `C t cost best res retry J` line per check point (every
  400 swaps on programs with >= 150 values; res 1 pass / 0 fail / -1 not checked because cost > best + 1; J = Jaccard of the
  current value set to the start set), an `F pid k t cost best n v1..vn` line for every failed check (set in the failed
  schedule's order) and a `D ...` line for every c < best state whose onState schedule failed (dropped). `--verbose` adds an
  `RCSTAT` line (checks, failures, rollbacks, wasted time = walk time thrown away by rollbacks, J minima, strong calls).
  Offline mode `--recheck FILE --rtries T --riters I [--strong N] [--shuffle 1] [--reps R] [--emit 1]` re-schedules dumped sets.
  Variant options: `--strongchk N` / `--strongos N` (stronger scheduler after a failed check / onState schedule), `--walls N`,
  `--chkretry T I`, `--osretry T I`, `--chkk K` (rollback only after K consecutive failures).
- strongSchedule (new, in tw_rc.cpp and prod/triwalk.cpp): annealing over the same order + derivation state as schedule(),
  with the round 12 regwall land48 ideas (own code): smooth energy (40 d + 20 d^2 above the limit, 6^(L-47) within 6 below),
  moves focused on the steps at the peak (drag a value with its operand / reader chain, shift a value or a reader in its
  window, switch a reader's derivation), T 3 -> 0.05 twice, stop at the first fit. Draws from its own Rng (srng), so the
  walk's rng stream is untouched.
- `recheck48.py`: strong reference check with research/round12/regwall/land48_bin --mode batch: up to 3 random orders x 5 CPU-s,
  stop at the first fit; fits are allocated (land.alloc), validated with src/validate.py, saved to found/ if shorter than the store.
- `run_arm.sh ARM SECS SEED BIN "args" PIDS`: 2 workers, nice 15, --cpu budgets. `summ.py ARM`: table.
- Programs (store 7 Dec 18:20, all 'rand' by pclass, length >= 200): scored_0002 (230, 60-bit), scored_0167 (233, 60-bit),
  scored_0612 (244, 60-bit), scored_0748 (213, 50-bit), scored_0004 (200, 50-bit), scored_0255 (257, 60-bit). Inputs in in/.

## Task 1: how often the cheap check is wrong (stock behaviour, 150 CPU-s per program, seed 1, production args)
Instrumented stock runs (`run_arm.sh stock 150 1 tw_rc ""`; tw_rc with default flags = stock):
| puzzle | len | swap/s | check points | checks (cost <= best+1) | failed | rollbacks | walk time thrown away | min J kept at <= +1 | events |
|---|---|---|---|---|---|---|---|---|---|
| scored_0002 | 230 | 2796 | 1048 | 189 | 171 | 171 | 143.6 s (96%) | 0.689 | 0 |
| scored_0004 | 200 | 3293 | 1235 | 516 | 298 | 298 | 111.6 s (74%) | 0.671 | 0 |
| scored_0167 | 233 | 2611 | 979 | 130 | 118 | 118 | 147.0 s (98%) | 0.698 | 0 |
| scored_0255 | 257 | 1630 | 611 | 76 | 76 | 76 | 148.0 s (99%) | none kept | 0 |
| scored_0612 | 244 | 2119 | 794 | 119 | 119 | 119 | 149.5 s (99.7%) | none kept | 0 |
| scored_0748 | 213 | 4662 | 1748 | 123 | 123 | 123 | 73.0 s (49%) | none kept | 0 |
| total | | 2852 | 6415 | 1153 | 905 (78.5%) | 905 | 772.7 of 900 s (86%) | | 0 |
"Thrown away" = sum over rollbacks of the time since the last kept state (last passing check, last rollback or start).
In 0002 and 0167 every pass came in the last 30 s (cold end of the schedule); before that the walk was put back on the
start program each time it came within +1. No c < best state was reached, so onState dropped nothing (0 D lines).

Offline re-check of the 905 failed sets (every one dumped):
- the same cheap check again (1 try x 4000 iterations, fresh rng): 88 / 905 pass (9.7%) - pure noise of the check;
- strongSchedule, 100k iterations (about 0.01-0.15 CPU-s): 561 more pass; together 649 / 905 = 71.7% fit 48 registers
  (every emitted program validated with src/validate.py at 48: 649 valid, 0 invalid). By program: 0002 148/171 (87%),
  0004 289/298 (97%), 0167 81/118 (69%), 0748 93/123 (76%), 0612 38/119 (32%), 0255 0/76.
- sample of 48 (8 per program): land48 batch (3 random orders x 5 CPU-s, the regwall reference) fits 32, strongSchedule 1M
  iterations 33, strong 100k 26; union land48 or strong-1M = 34 / 48 (71%). land48 and strong-1M disagree on 3 sets
  (1 only land48, 2 only strong). 14 sets fit with nothing; 0255's 8 all stay at 49 x 1-2 (probably real walls).
- Positive / negative controls for strongSchedule: the store set of scored_0774 (258, known to fit 48; xinzex/viktor) in 4
  random orders: cheap check 0/4, strong 1M 2/4 (0.8 CPU-s). The store set of scored_0470 without its repeated value (239,
  needs 49 by regwall): strong 1M 0/4.
=> False-negative rate of the cheap check: >= 72% of its failures (lower bound, every one proven by a valid program). The
   rollback throws away 86% of the walk on these programs. Dropped c < best states in stock: 0 (the walk never gets there).

## Task 2: variant V1 = strong retry on failure (tw_rc --strongchk 100000 --strongos 1000000 --walls 8), same 6 programs
| puzzle | swap/s stock -> V1 | checks failed (cheap) | fixed by strong | rollbacks stock -> V1 | thrown away stock -> V1 | strong CPU-s | kept excess-0 / +1 check states stock -> V1 | min J kept |
|---|---|---|---|---|---|---|---|---|
| scored_0002 | 2796 -> 2815 | 192 | 147 | 171 -> 45 | 96% -> 26% | 9.1 | 6/12 -> 14/144 | 0.689 -> 0.682 |
| scored_0004 | 3293 -> 3675 | 246 | 235 | 298 -> 11 | 74% -> 2% | 2.2 | 125/93 -> 147/192 | 0.671 -> 0.664 |
| scored_0167 | 2611 -> 2454 | 143 | 73 | 118 -> 70 | 98% -> 59% | 10.1 | 3/9 -> 5/79 | 0.698 -> 0.686 |
| scored_0255 | 1630 -> 1630 | 86 | 2 | 76 -> 84 | 99% -> 99.6% | 11.6 | 0/0 -> 1/1 | - -> 0.782 |
| scored_0612 | 2119 -> 2128 | 103 | 28 | 119 -> 75 | 99.7% -> 73% | 10.2 | 0/0 -> 5/26 | - -> 0.704 |
| scored_0748 | 4662 -> 4749 | 228 | 197 | 123 -> 31 | 49% -> 16% | 5.2 | 0/0 -> 24/185 | - -> 0.694 |
| total (900 CPU-s each) | 2852 -> 2909 | 998 | 682 (68%) | 905 -> 316 (-65%) | 86% -> 46% | 48.4 (5.4%) | 134/114 -> 196/627 (3.3x) | |
- Events (strictly shorter): 0 in both arms. c < best states reached: 0 in both arms (no D lines, no walls): at these budgets the
  walk never got below the frontier, so "dropped wins" = 0 / 0.
- Throughput: swaps per CPU-s +2% overall (the strong calls cost 5.4% of the time, the 589 avoided loadSet rollbacks pay for it).
- Distance: the minimum Jaccard to the start among kept states at excess <= +1 moves only from ~0.69 to ~0.68: without the
  rollbacks the walk stays in the same cloud around the frontier program (round 12 think E6/E7), it just keeps its states.
- scored_0255 stays a real wall (strong fixes 2 of 86; land48 0 of 8): the check is right there.

## Small programs: 20 Nov control and identity
- 20 Nov control (research/round10/learn/in20, 12 pure programs of 89-128 instructions), final patched triwalk (tw_prod =
  prod/triwalk.cpp before the CPU cap; the cap only acts inside strongSchedule), 60 CPU-s, production args: seed 1 = 78,
  seed 2 = 92, total 170 (BRIEF's stock reference 76 / 70 and 60, ~136 +- 15, measured with the older, slower engine).
  strongSchedule was called 0 times in all 24 runs (verbose line "strong 0/0"), rollbacks 0: on these programs the patched
  engine executed exactly the stock code path, so 170 vs 136 is run-to-run timing noise plus the newer engine, not the patch.
- Deterministic identity (idtest/: copies of stock and patched engines with a clock that ticks once per walk iteration,
  100k iterations, seed 3): for triwalk, twspare and tw_rex_fast, (a) small program scored_0071 with the patch's defaults and
  (b) scored_0002 with --strong 0 --strongos 0 --walls 0 give byte-identical stdout and identical stderr (after removing the
  new "strong / walls" fields); (c) scored_0002 with defaults differs (strong 2/2, rollbacks 3 -> 0), as it should.
- W lines: scored_0470 store program (240 with one repeat; the 239-value set needs 49 registers, regwall) as input, 10 CPU-s:
  triwalk and twspare print 8 W lines (cost 239), tw_rex 1 (replicas' walls merged and deduplicated); no R line (correct).
  There strongSchedule runs on every onState call (each 239 set fails); the CPU cap (--strongshare 0.25 + 1 s) bounds it.
  In the store only scored_0470 starts below its own length (one repeated value), so the cap binds nowhere else.

## Deliverable: regcheck.patch (applies with `patch -p1` from /home/user/classy/elf; checked on a copy)
Changes kaggle/engines/tri/triwalk.cpp, twspare.cpp, tw_rex_fast.cpp (generated by mkprod.py from the originals and the strong
block of tw_rc.cpp; the patched files are prod/*.cpp):
- strongSchedule / strongOrder (about 90 lines, own Rng srng seeded from the walk's seed) after schedule();
- periodic check: `schedule(o2, 1, chkIters) || (strongChk > 0 && strongSchedule(o2, strongChk))` before the rollback;
- onState: `schedule(out, 3, 60000) || (strongOs > 0 && strongSchedule(out, strongOs))`; on failure the set goes to a wall bank
  (up to --walls, deduplicated by value set, smallest cost first);
- equal-length end state (V block): the same strong retry (--strong iterations);
- options --strong N (default 100000), --strongos N (1000000), --walls N (8), --strongshare X (0.25; tw_rex: per replica X / R);
  all three 0 = previous behaviour; verbose line gains "strong calls/ok strongT s walls n" (tw_rex: in the rex line);
- stdout: after the R/V block, one line per wall below the final best: `W <id> <cost> <n> v1 .. vn` (values in schedule order).
runner.py: no change needed. parse_elf and parse_blocks only read blocks whose first token is R or V and skip every other line
(k += 1), so W lines are ignored; R/V formats are unchanged; engine stderr is not parsed. To use the walls, parse_elf (or the
kernel driver) would collect lines starting with "W", and the kernel would write them to its output as walls.txt in the
tw_dump line format that research/round12/regwall/land.py --values and batch.py read: `<pid> w<cost> <n> v1 .. vn`.

## Replication with the real binaries (seed 2, 150 CPU-s per program; tw_stock = kaggle triwalk.cpp, tw_prod = patched)
| | stock | patched |
|---|---|---|
| swaps per CPU-s (mean of 6) | 2983 | 2830 (-5%; seed 1 with tw_rc: +2%) |
| checks / failed cheap | 1249 / 989 (79%) | 1096 / 966 |
| fixed by strongSchedule | - | 707 of 966 (73%), 44.5 CPU-s = 4.9% of the time |
| rollbacks | 989 | 259 (-74%) |
| strictly shorter / dropped c < best / W lines | 0 / 0 / 0 | 0 / 0 / 0 |
| equal-length end programs different from the input | 0 (V blocks of 0255 / 0612 = the input) | 1 (0002, J 0.736) |
(summrep.py 2; per program in rep/.)

## Verdict: PROMISING
- Kill rule of the task ("false negatives > 20% of failed checks, or any dropped c < best state that fits"): false negatives
  >= 72% of failed checks (649 / 905 proven by a validated 48-register program; land48 reference on a sample 32 / 48, with the
  in-engine strong scheduler 34 / 48), so material. Dropped c < best states: 0 in all 24 large-program runs (stock and
  patched): the walk does not get below the frontier in 150 CPU-s, so no dropped win was seen and none was found.
- The fix works mechanically at no measurable throughput cost (-5% .. +2% swaps per CPU-s, strong calls 5% of the CPU):
  rollbacks -65% / -74% (two seeds), walk time thrown away 86% -> 46%, kept bottom (excess <= +1) states 3.3x. It does not
  move the walk further from the frontier program (min J 0.69 -> 0.68): the walk stays in the same cloud, so the yield gain is
  unproven (0 events in 3,600 CPU-s of large-program runs in either arm; expected yield there is ~0.03 per CPU-h).
- Small programs: identical code path (0 strong calls in 24 control runs; byte-identical output under a deterministic clock).
- Next step: ship regcheck.patch (all three engines) and give the 133 random-like programs of length >= 200 an A/B slot
  (e.g. 20 CPU-h per arm, same programs and seeds; metric: wins, plus distinct equal-length end programs for the lineage pool);
  feed W lines (once runner collects them) to research/round12/regwall/land.py.

## CPU used
About 1.6 CPU-h (one or two processes at nice 15, --cpu budgets): stock arm 900 s, V1 900 s, replication 1,800 s, control
1,440 s, re-checks ~430 s (in-engine 100k / 1M, land48 sample 277 s), identity / functional tests and builds ~200 s.

## Files
tw_rc.cpp (instrumented copy + variant options + recheck mode), mkprod.py -> prod/{triwalk,twspare,tw_rex_fast}.cpp,
regcheck.patch (the deliverable), recheck48.py (land48 reference re-check), recheck_all.sh, valblocks.py, run_arm.sh,
run_ctl.sh, run_rep.sh, summ.py, summj.py, summctl.py, summrep.py; results in out/, rc/, ctl/, rep/, idtest/; dumps/ (5 MB,
ignored). found/ is empty.
