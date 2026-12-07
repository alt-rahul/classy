# Round 12 bigctl: large-program control with known slack, regcheck A/B, big_rand tuning (7 Dec)

(final, 7 Dec 22:30; verdict at the bottom)

## Control (src/mk_ctl.py -> in/, control.json)
- 12 random-like puzzles (pclass 'rand', today's store length >= 200), sampled with seed 2026 from the 131 of 132
  whose 20 Nov store program (git 531da57) is 5-25 instructions longer than today's store and valid: 5 of 50-bit,
  6 of 60-bit plus scored_0167 (the think agent's E3 puzzle).
- Inventory (src/inventory.py, inventory.json): slack of the 20 Nov store over today's store is 5-25 for 131 of 132
  (median 12); 25 Nov public (first history version) median 6, 96 of 132 in 5-25.

| puzzle | start (20 Nov) | today | slack | bits | targets | family |
|---|---|---|---|---|---|---|
| scored_0057 | 213 | 202 | 11 | 50 | 30 | independent |
| scored_0104 | 227 | 216 | 11 | 50 | 32 | independent |
| scored_0167 | 250 | 233 | 17 | 60 | 29 | independent |
| scored_0269 | 270 | 258 | 12 | 60 | 32 | independent |
| scored_0445 | 230 | 217 | 13 | 50 | 32 | independent |
| scored_0655 | 255 | 240 | 15 | 60 | 30 | independent |
| scored_0698 | 225 | 203 | 22 | 60 | 31 | mixed |
| scored_0771 | 257 | 242 | 15 | 60 | 30 | independent |
| scored_0784 | 218 | 208 | 10 | 50 | 30 | independent |
| scored_0848 | 245 | 236 | 9 | 60 | 28 | independent |
| scored_0859 | 218 | 207 | 11 | 50 | 30 | independent |
| scored_0932 | 226 | 202 | 24 | 60 | 31 | mixed |
Total slack 170.

## Engines (bin/, ignored; built with g++ -std=c++17 -O3 -march=native)
- bin/tw = kaggle/engines/tri/triwalk.cpp as committed (regcheck patch applied, commit 1ef5d7c), copy in src/triwalk.cpp.
- bin/twx = src/twx.cpp: the same file plus `--ev` (stderr line `E t best` at each new best, t = CPU-s since the engine
  was built), `--chk N` (periodic register check every N accepted swaps for programs >= 150 values; 400 = production),
  `--chkiters I` (cheap check iterations, 4000 = production). Without these flags the search is the same code path
  (diff: 6 lines, only cerr output and the two constants made settable).

## Harness
- src/runq.py JOBS 2: <= 2 processes, nice 15, `--cpu --time T`, CPU per job from wait4 rusage (out/*.cpu).
- src/summ.py PREFIX...: recovered = start - final best per run, rollbacks (back), strong calls, swap/s.

## A/B on the control (jobs_ab.txt; 12 puzzles x 2 seeds x 120 CPU-s, production args `--rb 0.85 --deep 0.4 --pu0 0.02
## --pu1 0.0005`, all on bin/twx with --ev --trace 24; src/final.py)
Arms: old = `--strong 0 --strongos 0 --walls 0` (pre-patch behaviour, byte-identical per regcheck idtest); pat = patched
defaults; sh5 = `--strongshare 0.5`; cap1 = patched defaults with `--cap 1` (my 4th arm: the rebuild move's +1 up-move is
allowed only at cost <= best instead of <= best + 1; reason below).

Recovered instructions (start - final best), rollbacks in brackets:
| puzzle | slack | old s1 | old s2 | pat s1 | pat s2 | sh5 s1 | sh5 s2 | cap1 s1 | cap1 s2 |
|---|---|---|---|---|---|---|---|---|---|
| 0057 | 11 | 0 (87) | 0 (1) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| 0104 | 11 | 0 (4) | 0 (0) | 2 (8) | 0 (1) | 1 (11) | 0 (20) | 1 (2) | 0 (6) |
| 0167 | 17 | 0 (47) | 0 (5) | 0 (36) | 0 (46) | 0 (0) | 0 (33) | 0 (151) | 0 (132) |
| 0269 | 12 | 0 (66) | 0 (63) | 1 (28) | 0 (61) | 1 (35) | 1 (44) | 1 (103) | 0 (6) |
| 0445 | 13 | 0 (0) | 0 (1) | 0 (2) | 0 (1) | 0 (24) | 0 (0) | 0 (0) | 0 (57) |
| 0655 | 15 | 0 (5) | 0 (2) | 1 (1) | 0 (7) | 0 (6) | 0 (13) | 0 (100) | 0 (41) |
| 0698 | 22 | 0 (0) | 0 (0) | 0 (1) | 0 (0) | 0 (2) | 0 (0) | 0 (0) | 0 (0) |
| 0771 | 15 | 0 (0) | 0 (0) | 0 (24) | 0 (26) | 0 (10) | 0 (4) | 1 (37) | 1 (34) |
| 0784 | 10 | 0 (49) | 0 (1) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| 0848 | 9 | 0 (73) | 0 (61) | 0 (26) | 0 (11) | 0 (51) | 0 (55) | 0 (104) | 0 (62) |
| 0859 | 11 | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| 0932 | 24 | 0 (0) | 0 (6) | 0 (0) | 0 (0) | 0 (1) | 0 (1) | 0 (0) | 0 (2) |

| arm | seed 1 | seed 2 | total (of 170 slack) | improved runs | per CPU-h | rollbacks s1 / s2 | strong calls / ok | swap/s |
|---|---|---|---|---|---|---|---|---|
| old | 0 | 0 | 0 (90% Poisson [0, 3.0]) | 0 / 24 | 0.0 | 331 / 140 | - | 2245 / 2557 |
| pat | 4 | 0 | 4 ([1.4, 9.1]) | 3 / 24 | 5.0 | 126 / 153 | 453 / 173 | 2280 / 2490 |
| sh5 | 2 | 1 | 3 ([0.8, 7.7]) | 3 / 24 | 3.75 | 140 / 170 | 605 / 281 | 2404 / 2451 |
| cap1 | 3 | 1 | 4 ([1.4, 9.1]) | 4 / 24 | 5.0 | 497 / 340 | 1726 / 877 | 2359 / 2498 |
- Noise: seed-to-seed spread of an arm's total is 0-4 (pat 4 vs 0). sh5 is in practice a replicate of pat: the strong CPU cap
  (0.25 x elapsed + 1 s) never bound in pat (max strongT 5.0 s of 120 s), so `--strongshare 0.5` changes nothing except on a
  wall-heavy puzzle (sh5 s1 0269: strong 48 calls / 1 ok, 23 s). pat + sh5 = 7 in 48 runs is the best estimate of the
  patched default: 0.15 instructions per 120-s run, 4.4 per CPU-h.
- Old vs patched: 0 in 24 runs vs 11 in 72 runs (pat 4, sh5 3, cap1 4). Exact conditional test (instructions as Poisson
  events, CPU ratio 3): P(old = 0 | equal rates) = 0.042; P(old = 0 | patched only 1.3x better) = 0.081. Per arm: pat
  vs old 0.0625 / 0.102. Bootstrap over puzzles of (pat+sh5)/old: 5% bound 2.0 (with +0.5 smoothing).
- All recovery is on 4 of 12 puzzles (0104, 0269, 0655, 0771); the other 8 gave 0 in 96 runs in every arm. Events came at
  21-107 s (no phase preference visible in 11 events).
- Rollbacks: patched -62% on seed 1 (331 -> 126) but +9% on seed 2 (140 -> 153): on this stale control the walk is rarely
  within +1 of the best, so the check matters less than on frontier programs. cap1 doubles the checks (more time at +1) and
  its rollbacks (837), each failed cheap check now mostly fixed by strongSchedule (877 of 1726 calls ok).
- Where the walk sits (excess = cost - best at the 12 trace points of the second half of each run): old 0/+1/+2/+3+ = 1 / 3 /
  26 / 70%; pat 1 / 7 / 31 / 61%; sh5 1 / 7 / 31 / 59%; cap1 2 / 21 / 21 / 56%. In the cold half the walk is at +3 or more
  most of the time: 120 s does not anneal a 210-270-value program back down to its start, let alone below it.
- W lines (sets below the start that no scheduler fitted in 48 registers): only in cap1 (0655 s1: 3, 0445 s2: 3, 0655 s2: 2).
- Equal-length end programs (V blocks): old 19 (all identical to the input), patched arms 21 (one different, J 0.77).
- Every R / V block validated (src/valblocks.py, src/validate.run at 48 registers): 10 R, 40 V, 0 invalid; none is shorter
  than today's store (all R are stale-lineage programs 1-2 below the 20 Nov start).
- Why cap1 as the 4th arm: the think agent's E5 showed that 4x and 20x colder schedules leave the cost at +1..+4 on 0167;
  with `--cap 2` the rebuild move takes +1 steps whenever cost <= best + 1 regardless of temperature, so I tested halving
  that allowance. It moves the walk to +1 (21% vs 7%) but does not change the yield (4 vs 4).

## Step 3: run length (jobs_ab.txt rl900 / rl300, src/rl.py), patched default, production args
Subset: the 4 puzzles that moved in any seed-1 run of the patched arms (0104 0269 0655 0771). The 120-s reference uses only
the seed-2 runs of pat and sh5 (independent of the selection); the seed-1 runs are listed for comparison but are biased.
| run length | runs | CPU-s | recovered | improved runs | per CPU-h | per run |
|---|---|---|---|---|---|---|
| 120 s (pat s2 + sh5 s2) | 8 | 960 | 1 | 1 | 3.7 | 0.13 |
| 120 s (all 16 patched-default runs, incl. the selecting seed 1: biased) | 16 | 1,920 | 7 | 6 | 13.1 | 0.44 |
| 300 s (seeds 21, 22) | 8 | 2,400 | 0 | 0 | 0.0 | 0 |
| 900 s (seed 11) | 4 | 3,600 | 2 (0269 at 58 s, 0771 at 453 s) | 2 | 2.0 | 0.5 |
- Unbiased pool: 3 instructions in 6,960 CPU-s (1.6 per CPU-h) on the 4 "movers". Under one common rate the expected counts
  would be 0.4 / 1.0 / 1.6 for 120 / 300 / 900 s; observed 1 / 0 / 2. No detectable effect of run length; also no power to
  see a 3x one. The 13.1 per CPU-h of the selecting runs fell to 1.6 on fresh runs (regression to the mean: part of
  "moving" was luck).
- A 900-s run ends like a 120-s run: excess +2..+3 over its best in the last quarter (traces in out/rl900_*.err; 67-70% of
  the CPU in rebuild / deep moves, rbT 541-632 s of 900). Slower cooling does not bring the walk lower on these programs.
- Not run (budget): 1800 s, schedule (pu0 / pu1), chkEvery (`--chk`, built into bin/twx), rb / deep. At this control's
  yield none of them can be resolved at the remaining CPU (see power below).

## Power of this control
- Patched default yields 7 instructions in 48 runs x 120 s (5,760 CPU-s) = 4.4 per CPU-h on 12 puzzles with 170 slack
  (all patched arms: 11 in 8,640 CPU-s, 4.6 per CPU-h). Recovery is concentrated in 4 puzzles; 8 of 12 never moved in 96+
  runs. For comparison the pure 20 Nov control gives ~136 per 0.4 CPU-h (~340 per CPU-h): large stale programs are ~75x
  harder per CPU.
- Detecting a 1.3x effect at 2 standard errors needs ~116 instructions per arm (Poisson; more with the overdispersion seen
  here) = ~25 CPU-h per arm at 4.5 per CPU-h. Effects of >= 3x are visible at ~3 CPU-h per pair of arms (as old vs
  patched was). So the control has power only for large effects.

## Verdict
- Patch (regcheck): PROMISING / weak PASS on this control. old 0 instructions in 24 runs (2,881 CPU-s); patched arms
  4 / 3 / 4 (pat / sh5 / cap1), together 11 in 72 runs. P(old = 0 | equal rates) = 0.042 (instructions as events;
  0.056 with improved runs as events); P(old = 0 | patched only 1.3x better) = 0.081 (0.10 with runs). So >= 1.3x holds at
  ~90% one-sided confidence, not at 95%. Yield ratio: unbounded point estimate (old = 0); smoothed (x+0.5)/(y+0.5) 8-9x;
  bootstrap over puzzles 5% bound 2.0 (pat + sh5). Seed-to-seed spread is as large as the effect (pat 4 then 0).
  The 120-s gain is small in absolute terms: 0.15 instructions per 120-s run.
- `--strongshare 0.5` = defaults (the 0.25 cap never binds: max strongT 5 s of 120 s in pat; only wall-heavy 0269 used 23 s).
- `--cap 1`: same yield (4 vs 4), more time at +1 (21% vs 7%), 2x more rollbacks; no reason to change.
- Run length: 120 / 300 / 900 s give 1 / 0 / 2 instructions in 960 / 2,400 / 3,600 CPU-s (1.6 per CPU-h pooled): no
  effect detected; nothing supports 1800 s over shorter runs, and nothing supports shorter runs either beyond noise.

## Recommended big_rand config
- Engine: the shipped patched triwalk with its defaults (`--strong 100000 --strongos 1000000 --walls 8 --strongshare 0.25`)
  and the production args `--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005`, `--cap 2`. Do not ship sh5 or cap1 (no effect).
- Run length: no measured basis to prefer 1800 s; per CPU, 120-900 s runs are equal within noise. If the kernel scheduling
  allows, 600 s gives 3x more restarts from the latest store program at equal CPU; this is an operational choice, not a
  measured win.
- Allocation flag: even with 9-24 instructions of known slack per program the engine recovers ~1.6-4.4 instructions per
  CPU-h on these programs (0.15 per 120-s run), against ~340 per CPU-h on the pure 20 Nov control. On the converged
  frontier the rate will be far lower. The 30% share of Kaggle compute for big_rand rests on the public under-walking these
  programs (think section 4), not on our engine descending on them; this control finds no engine setting that does.
- Next step if large-program tuning continues: a powered A/B needs ~25 CPU-h per arm on this control (or a control with a
  much higher yield). Candidates worth that: the walk sits at +2..+3 above its best at the cold end of every run length,
  with ~2/3 of the CPU in rebuild moves (rbT 541-632 of 900 s); `--rb 0.5` and a final no-up-move descent phase are the
  first things to try. W lines (cap1: 0655, 0445) can go to research/round12/regwall/land.py.

## Found programs
None. All 12 R blocks (stale-lineage programs 1-2 below the 20 Nov start) and 42 V blocks validated with
src/validate.run (0 invalid); none is shorter than today's store. found/ is empty.

## CPU used
108 runs, 17,522 CPU-s = 4.87 CPU-h (A/B 96 x 120 s = 11,520; 900-s runs 3,600; 300-s runs 2,400), at most 2 engine
processes, nice 15, --cpu budgets. Python analysis negligible. Note: swap/s varied 1,640-3,200 with machine load (other
agents), an extra noise source on CPU-time budgets.

## Files
src/inventory.py (+ inventory.json: old-version lengths of the 132 candidates), src/mk_ctl.py (+ control.json, in/),
src/triwalk.cpp (copy of the shipped engine), src/twx.cpp (+ --ev --chk --chkiters), src/runq.py, src/chain.py (chained
runs, written but not used), src/summ.py, src/final.py (A/B tables and tests), src/trace.py (excess at trace points),
src/rl.py (run length), src/valblocks.py (validation, found/), jobs_ab.txt, logs/q_ab.log, out/ (stderr with E / trace
lines, stdout R / V / W blocks, .cpu = user sys wall status).
