# round 12 regwall: landing value sets that are shorter than the store but do not fit 48 registers

(final; results at the bottom)

## Sources and licences
- viktorbarbarich dataset `santa-2026-value-graph-lns-programs` (Kaggle API: CC0, v105, 7 Dec 13:07): best_programs.csv,
  rescheduled_programs.csv. Scanned: 0 programs shorter than our store (all valid at 48).
- viktorbarbarich notebook `two-free-points-fit-it-into-48-registers` (v110, Apache 2.0 by Kaggle default): still only the
  two CHALLENGE sets (scored_0450 258, scored_0774 258); 0774 is landed (store 258). Same 0450 set as
  `research/round9/regwall/sets/scored_0450_258_vb.json`.
- zhurunda dataset `santa-2026-register-wall-audit` (Kaggle API: CC0, v19): best_programs.csv / submission.csv; 0 programs
  shorter than our store.
- xinzex notebook `santa-2026-cross-cone-cascade-lb-125-061` (Apache 2.0): read in full (cell 9, t5_sva_demo.cpp). Idea used
  (own implementation, not compiled from theirs): exact bit-parallel removability (Ross Wade "Theorem 5": rho[x] bit j = x
  stays derivable without j, least fixed point) for collapse after injecting spare values.
- Notebooks read for known cases (Apache 2.0): jinusun register-wall atlas (scored_0129 255-sets, since landed by ozertuu),
  joeqrq "The Register Wall", avazaku "Live Range Compactor" (scored_0470 239, scored_0129 255 at 49, scored_0051 260 at 51;
  0051 and 0129 graphs never released and both now equal the store), georgymamarin, vijaikm (no sets).
- Our own: research/round9/regwall (fit48, sets, walk results: 0774 and 0470 stalled at 49 x 4 steps).

## Known open cases (store at 7 Dec 14:40)
| puzzle | set | store | need before |
|---|---|---|---|
| scored_0450 | 258 (viktorbarbarich CHALLENGE) | 259 | 50 (fit48: 14 steps, excess 39) |
| scored_0470 | 239 (store program minus the repeat of 63814) | 240 | 49 (fit48: 5 steps) |
| scored_0774 | 258 (viktorbarbarich) | 258 (landed by xinzex/viktor) | positive control |

## Tools (this folder)
- `land48.cpp` / `land48_bin`: order + recipe annealer (fit48 core) with modes
  - `--mode super`: superset annealing (spare values inactive; a recipe switch activates them; values without readers drop
    out; length cap Lt with penalty) - exploratory;
  - `--mode walk`: set walk, inject + exact collapse (removability) + warm-start annealing (proposals mostly collapse
    back to the same set: 99 % "same" on 0470);
  - `--mode xwalk` (best): exchange walk. Each proposal forces 1..kmax exchanges (a non-target value alive across a
    near-peak step leaves; all its readers switch to recipes over present values plus one common new value), then
    re-anneals the order 0.5 CPU-s from the warm start and accepts by Metropolis (Tw). Near-misses (49 x <= landover)
    get a longer landing anneal (landsecs, probability landp). `--xr` = max readers of an exchanged value;
  - `--mode batch --sets FILE`: score many value sets (tw_dump format), chained warm start (--chain 1, --ref FILE) plus
    demand-driven cold starts;
  - `--remat R`: clones of the R hottest values (rematerialisation; only useful for sets 2+ shorter than the store).
- `land.py`: wrapper (input from steps / program / store), register allocation with repeat-aware instances, validation with
  src/validate.py, writes found/<pid>.json.
- `batch.py`: score a tw_dump file of sets.
- `twalk.py`: register-guided walk: tw_dump trajectory (registers relaxed to 64) -> batch scoring -> move to the best set.
- `scan_csv.py`: find programs in a public CSV that are shorter than the store but fail only at 48 registers.

## Fleet recipe: a "landing" step for walk output (not applied; kaggle/ is outside this folder)
Today triwalk drops every shorter set that its own scheduler cannot fit: `onState()` in
kaggle/engines/tri/triwalk.cpp (about line 572) does `if (c < best) { if (schedule(out, 3, 60000)) {...} }` and a failed
schedule is lost. Proposed change, three small parts:
1. triwalk.cpp: keep a small wall bank. In `onState()`, when `c < best` and `schedule(...)` fails, store
   `{c, orderedSet()}` (dedupe by a hash of the value set, keep at most 8, smallest c first). At the end of the run, next to the
   R/V blocks, print one line per bank entry: `W <pid> <c> <n> v1 .. vn` (values in the walk's order; starts excluded).
2. kaggle/runner.py: in `parse_elf`, collect `W` lines and write them to the kernel output as `walls.txt` in the tw_dump
   line format that land.py reads: `<pid> w<c> <n> v1 .. vn`.
3. Local landing job (CPU, nice 15), per wall line, cheapest first:
   - triage: `python3 research/round12/regwall/batch.py <pid> walls_<pid>.txt --eval 0.6 --lt <c>` (about 1 CPU-s per set) and keep sets
     at 49 registers with small overflow;
   - land: `nice -n 15 python3 research/round12/regwall/land.py <pid> --values walls_<pid>.txt --lt <c> --secs 600
     --spares 300 --lam 200 --extra "--mode xwalk --kmax 3 --Tw 8 --eval 0.5 --first 10 --landover 1 --landp 0.15
     --landsecs 6 --xr 6"`;
   - only when c <= store - 2: add `--lt <store-1> --remat 6` (each clone costs one instruction);
   - land.py validates with src/validate.py at 48 registers and writes found/<pid>.json only if strictly shorter
     than the store.

## Results (CPU seconds; one process at nice 15)
Scheduler noise (important for any landing step): the known 48-register set of scored_0774 (xinzex, store 258) given in
three random orders scores 49x1 / 50 / 49x2 after a 0.5 CPU-s anneal, 49x1 / 51 / FIT after 2 s, and FIT after 5 s for
the 50-start. A set that fits can look like 49 x 1-2 in a short evaluation, so near-misses need a longer landing try.

Mode comparison on the scored_0774 positive control (start: viktor's 258 set at 49 x 17, or our round 9 walk set 49 x 4):
| run | CPU | start | end | set shared with start |
|---|---|---|---|---|
| super, T0 3 / 20 / 60 (spares 300, lambda 200) | 60 s each | 49 x 18 | 49 x 11 / 49 x 11 / 49 x 21 | 253 / 253 / 257 |
| super + quench + drift | 60 s | 49 x 18 | 49 x 17 | 255 |
| super, earlier long run | 400 s | 49 x 18 | 49 x 16 | 253 |
| xwalk (forced exchanges + 0.5 s re-anneal + Metropolis, Tw 8) | 360 s | 49 x 4 | 49 x 2 (after 19 s) | 247-250 |
| xwalk continued from 49 x 2 (readers <= 6, 55 landing tries x 6 s) | 600 s | 49 x 2 | 49 x 2 (435 sets) | 246 |
None landed the control within these budgets (xinzex's landed set shares 235/258 with viktor's set and 235 with our 49x4
set). The xwalk mode is the only one that moved the 49 x 4 sets at all.

Open cases:
| run | CPU | start | end | shared with start |
|---|---|---|---|---|
| 0470 super (T0 20, drift 2, quench 1, spares 300) | 1200 s | 49 x 4 (round 9 walk set) | 49 x 4, set never moved | 239 |
| 0470 xwalk (kmax 3, Tw 8, exchange readers <= 4) | 1200 s | 49 x 4 | 49 x 4 on every one of 1967 evaluated sets | down to 211 |
| 0450 xwalk (kmax 3, Tw 8, readers <= 6) | 600 s | 50 (14 steps, excess 39) | 49 x 3 after 30 s, 49 x 2 after 421 s | 232-239 |
| 0450 xwalk continued from the 49 x 2 set (landing tries: 86 x 6 s) | 900 s | 49 x 2 | 49 x 2 (626 sets) | down to 244 |
0470 looks structurally stuck: on the 49 x 4 plateau the 48 values alive at a peak step always include 17-18 hubs with
more than 4 readers and 2 starts, which one-for-one exchanges cannot retire.
| 0470 xwalk continued, readers <= 8, kmax 4, landing tries on | 600 s | 49 x 4 | 49 x 4 (962 sets) | down to 221 |

Why 0470 does not move: between the round 9 49 x 4 set and the end of the walk (219/239 values shared) the 43 values
alive across all four peak steps are 41 the same. The walk changes values away from the bottleneck; the core values
(1 to 8 readers each) have readers without any alternative recipe that avoids them, so one-for-one exchanges cannot
touch them. Breaking it needs a two-level move (replace a core value AND its reader, e.g. xinzex's private-cone destroy
+ rebuild with up to 2 new values), which land48 does not have yet.

## Summary (7 Dec)
- No PASS: found/ is empty. CPU used about 2.05 CPU-h (all runs nice 15, one at a time, budgets in CPU seconds).
- Register need before -> after (same length, store - 1):
  - scored_0450 (258 values, store 259): 50 (14 steps over, excess 39) -> 49 x 2 (sets sharing 232-244 of 258).
  - scored_0470 (239 values, store 240): 49 x 4 -> 49 x 4 (walked to sets sharing 211 of 239; peak core unchanged).
  - scored_0774 control (258, already landed by xinzex): 49 x 4 -> 49 x 2, not landed in 960 CPU-s.
- Best sets (steps JSON, inputs for the next run): logs/best_0450_xwalk2.json (49 x 2), logs/best_0470_xwalk2.json
  (49 x 4), logs/best_0774_xwalk2.json (49 x 2).
- Next step: add a two-level move to xwalk (retire a core value together with its single reader: rebuild the reader
  from present values plus up to 2 new values, a P1 meet-in-the-middle as xinzex describes), then run 0450 from its
  49 x 2 set and 0470 for about 1 CPU-h each; and make landing tries longer (5+ CPU-s from several orders) because the
  scheduler alone needs that long to fit a known 48 set.
