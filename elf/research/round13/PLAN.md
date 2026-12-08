# Round 13 plan - next bets after the feasibility tests (8 Dec)

State: store 125,040 at the start, 125,034 at the end of the tests (public merges), gold cutoff 123,881 (-1,159), deadline 28 Jan.
Evidence and reproduction: `NOTES.md`. CPU used for all tests: ~1.5 CPU-h.

## 0. Bottom line
- I did not find a bet with a measured chance of hundreds of instructions. The mechanism the anatomy and learn results
  pointed to - a generator of coherent added groups - now exists as an exact scan (`src/hub.cpp`), passes its positive
  control, and finds nothing where it would have to: 0 exchanges in 349 standing states at the store length, 0 in 161
  states one above it, 0 in the 12 pure 20 Nov control programs that hold 143 instructions of slack. Its only hits are
  on programs the public improved within days (1 of 76).
- So programs polished by the walk contain no missed coherent exchange of up to ~6 values (1-2 re-derived values, hub
  depth <= 4). The walk's gains come from drift plus uphill moves, not from a local group it fails to propose. Groups
  of 7-14 values and single cones of 5-6 new values are outside the scan, and exhaustive search for them costs
  10^10-10^13 probes per program (section 4).
- What is left is small or is a measurement, and I rank it that way below. On the compute law of round 12 think
  (gain ~ CPU^0.24), gold needs ~4.6x our efficiency or ~166k CPU-h; nothing here changes that law.

- Evidence that arrived while this ran (PROGRESS.md, 8 Dec): decomp KILLED (windows = 0.65x the full walk) and gpu KILLED
  (a 2x T4 session ~ 2 CPU cores). Both agree with the above: no locality to exploit, no cheap compute multiplier. Decomp
  also found the large 20 Nov programs share 7-11% of their values with today's store; my small random-like control
  programs are just as unrelated (Jaccard 0.10-0.15) and still descend at 40 per CPU-h, so the size factor of ~9 in
  section 2 is not explained by lineage distance alone.

## 1. Bet 1 (small, positive-controlled, nearly free): exact hub scan on every freshly changed program
Mechanism. One new value h (derived from the kept pool with <= 4 new values) through which 1 or 2 existing values are
re-derived (<= 1 intermediate each); win if the values that die outnumber the values added. This is the shape of public
step 114 (4 added, 5 removed) and, with one extension, step 18.
Feasibility numbers.
- Positive control: step 114 reproduced exactly in 5 CPU-s.
- BEFORE programs of 76 public random-like steps: 1 win (1.3%, 95% interval 0.03-7%) for 897 CPU-s = 1 per 15 CPU-min
  = 4 per CPU-h on such states. Best measured arm so far: tw_anneal@lin 0.83 per CPU-h.
- Standing states: 0 of 349 (upper bound 0.86%). So the scan pays only once per NEW state of a puzzle.
Expected gain. Supply is ~30 changed random-like programs a day (public merge) plus our own finds. At 1.3% that is
~0.4 wins a day for ~6 CPU-min a day: 20-25 by the deadline; with the step-18 extension (2 of 26 sampled steps instead
of 1) perhaps 40-50. The public reaches the same puzzles within days, so the lasting lead is about the last two weeks
of finds: 5-15 instructions. This is a polish, not a step change. Its merit is cost (0.1 CPU-h a day) and that it runs
before the first walk on a fresh program.
Kill test. 300 scans of freshly changed programs (10 days of merges, ~1 CPU-h): expected 4 wins at 1.3%; stop at 0
(probability 2% if the rate is real). Also stop if the extension does not reproduce step 18 from its BEFORE program.
Implementation sketch (Opus, ~1 day).
1. `src/hub.cpp` as is (stdin: limit, starts, `v op a b` lines in program order, targets; stdout `WIN ... | steps`).
   Driver: `src/hlib.py` (`order`, `prune`, `scan`, `apply`, `reorder`) + `research/round12/regwall/land.alloc` +
   `src/validate.py`; on an allocation failure pass the step list to `regwall/land.py --steps`.
2. Hook: after each store merge, scan every puzzle whose value set changed (`--maxd 4 --cap4 12 --time 12`; for
   programs >= 200 values `--time 60`), write `{pid: program}` to a found folder; the main session merges.
3. Extension for step 18: in the pass that builds backward entries, also emit entries whose FIRST backward step uses a
   one-op value f as the operand (x = v op f, f in F1, cost +1), only for roots with X >= 4. That multiplies the entry
   count by ~|F1| / 3N, so restrict f to F1 values with >= 2 stored derivations or <= 2^32, and keep j = 2.
4. Speed (optional, 5-10x): reuse backward sets between scans of the same puzzle (only roots whose descendants or X
   changed need new entries); the depth-3 tree join (iterating F1 with three divisions per entry) is 60% of the time -
   iterate only divisors for the product forms.

## 2. Bet 2 (a measurement that decides an allocation, ~12 CPU-h): random-like programs under 180 are not the large ones
Mechanism. No new move. The fleet skips all random-like puzzles (`skip_classes: rand`) on the strength of a replay of
four puzzles of 167-242 instructions (0 recovered in 10 CPU-h) and of bigctl (programs >= 200: 4.4 per CPU-h with 170
instructions of known slack, 1.6 on fresh runs).
Feasibility numbers (`src/t_size.py`). Same harness, engine and flags as bigctl, 12 random-like puzzles of 129-165
instructions, 20 Nov programs with 155 instructions of slack: 8 recovered in 12 CPU-min = 40 per CPU-h (8 events, +-35%).
Pure control ~340, large random-like 4.4. Two factors of ~9: class, and size inside the class. The random-like bucket
under 180 holds 36,850 instructions (257 puzzles, 29.5% of the score; 180-199: 13,404 in 70 puzzles; >= 200: 29,575 in
132) and the public gains 0.38-0.46% a week there.
Expected gain. Unknown on the frontier, which is why it is a measurement. If lineage walks on random-like programs
under 180 yield within 3x of the 0.83 per CPU-h measured on pure lineages, moving a fifth of the fleet there is worth
on the order of +50-150 by the deadline before erosion, and it is the only way to hold any lead on 29.5% of the score.
If the yield is at the frontier-walk level (~0.03), the skip stands with a measured reason for both size bands.
Kill test. Equal-CPU A/B through the lineage agent's harness (`research/round12/lineage/src/h2h.sh`): 24 random-like
puzzles of length < 180 with >= 2 pool lineages within 1 of best, 6 CPU-h per arm (pool lineages vs the same CPU on pure
lineages). Kill the re-entry if random-like wins are < 1/3 of the pure arm's, or < 2 in 6 CPU-h.
Implementation sketch. No engine work: `store/lineage_pool.jsonl` already holds 32 + 71 random-like lineages at
excess 0 / 1; select by `kaggle/queues.pclass == 'rand'` and store length < 180; run `tw_inst` / production triwalk
with production flags, 180 CPU-s per run, seeds 1-3; count runs ending below the store snapshot.
For programs >= 200 nothing in my tests supports more than the regcheck A/B already recommended (20 CPU-h per arm),
and with decomp killed I rank compute there below the under-180 band until that A/B shows a yield:
the scan found nothing in the 21 large BEFORE states (capped), and the size penalty has no local fix that I can see -
in these programs a shared value is used by targets spread over the whole program (fan-out 2.6-2.7), so a window that
may change the shared layer has to contain most targets (decomp: 16 targets for 54-76 values, mostly private).

## 3. Bet 3 (only if Bet 1 passes its kill test): wider exact joins, in this order
Each widening is justified by a class seen in the 7 small essential diffs of 26 sampled public steps.
| widening | covers | extra cost per program | expected hit rate on states about to improve |
|---|---|---|---|
| first backward step through a one-op operand (Bet 1 item 3) | step 18 | ~2x | +1 of 26 |
| 3 roots per hub (greedy extension of a pair that is within 1 of winning) | part of step 84 | ~1.2x | unknown, small |
| single cone at 5 new values, chain and one tree join (needs a materialised two-op table: ~4 x 10^7 entries, 0.6 GB, and 2 x 10^8 probes per root) | step 24 | ~10^10 probes = 10-15 CPU-min | +1 of 26 |
| single cone at 6 new values | steps 54, 108 (both 60-bit) | ~10^13 probes | not feasible |
Expected gain: at most a doubling of Bet 1 (so another 20-25 found, 5-15 lasting). The 5-value single cone costs ~100x
the pair scan for the same hit rate (1 win per ~6 CPU-h on states about to improve): do not build it.
Kill test: each widening must reproduce its step from the BEFORE program and add >= 1 win on the 76-state control at
no more than 3x the CPU; otherwise drop it.

## 4. Killed in this round (do not re-propose without a new reason)
| idea | test | result |
|---|---|---|
| exact coherent exchange as a move or polish on standing programs | 349 states at the store length, 161 at +1, 12 with 143 slack | 0 wins anywhere |
| exact equal-length exchanges as a lineage generator | scored_0010; 6 puzzles counted | 3-42 per state, Jaccard 0.98 after one |
| coherent add-side kick (complete valid program at L + 1 with a new group) + cold walk | 6 puzzles x 8 kicks x 3 CPU-s | 47 of 48 return to L, 0 keep the group; shared values replaced 0.28 per run vs 0.33-0.39 without a kick |
| the same with the removed values banned, chained (re-core lineage) | 146 kicks, 529 CPU-s, 2 puzzles | 2 accepts (1.4%); rule < 10% as in think E9 (1 of 80) |
| deep single-cone exhaustive rebuild (5-6 new values) | arithmetic on pool size, section 1 of NOTES | 10^10-10^13 probes per program for 3 of 26 steps |
Reason common to all: a polished program has no exchange of up to ~6 coherent values left, and every shared value
costs at least one instruction to replace even when its exact replacement group is supplied. The equal-length and +1
neighbourhoods are thin (3-42 and 350-1,130 exchanges per state, 4% of them touching a shared value, none two).

## 5. What I would not conclude
- The scan is partial on programs >= 200 (depth-4 hub searches capped at 12 per program; 21 of 76 control states and
  10 of 110 frontier states hit the time cap). "Nothing on large programs" is weaker than on the 40-bit ones.
- 1 of 76 is one event. The kill test of Bet 1 is sized for that.
- The size control has 8 events and one seed; it shows an order of magnitude, not a ratio.
- Exchanges are checked at set level and then allocated to 48 registers by a simple order-preserving insertion; the one
  real win (step 114) and all 48 + 48 kick programs that were walked validated at 48 registers, 6 kick programs did not
  allocate and were skipped.
