# Round 13 - coherent-group generators and the large random-like programs: feasibility tests (7-8 Dec)

Verdict first: no bet with a measured chance of hundreds of instructions was found. The mechanism the anatomy and learn
results pointed to (a generator of coherent added groups, used as a move, as a lateral generator, or as a kick) was built
as an exact scan and is KILLED in four forms. One small positive remains (scan on freshly changed programs), plus one new
control number (size vs class). The ranked plan is in `PLAN.md`. No shorter program was found; `found/` is empty.

All code here is my own except `src/tw_ban.cpp` (copy of `research/round12/anatomy/src/tw_gk.cpp`, itself triwalk by
goodpjw2008, Apache 2.0, plus one line). Public step data: `ishankarnick/santa-2026-frontier-programs` (Apache 2.0), parsed
data only, through `research/round12/anatomy/alib.py`.

## 1. What the small public steps are (src/s1.py, src/s2.py on anatomy's `data/ess2.pkl`)
The 7 sampled steps with a proven minimal diff of 4-9 added values:
| step | puzzle | bits | adds / removes | shape |
|---|---|---|---|---|
| 114 | 0829 | 40 | 4 / 5 | new hub h = x * y (x one op from the pool, y two); target T = h + a AND kept value k = b - h; k's old parent dies |
| 18 | 0154 | 55 | 5 / 6 | hub x (one op from the pool) -> 2-chain to a target (equal cost), and a 3-chain with one extra new operand to a kept value, freeing 4 |
| 24 | 0172 | 50 | 5 / 6 | one target: T = A - B, A a 3-chain, B a 2-chain (tree) replaces a 6-value cone |
| 54 | 0444 | 60 | 6 / 7 | one target: pure chain of 6 replaces a chain of 7 |
| 108 | 0786 | 60 | 6 / 7 | one target: chain of 6 replaces 7 |
| 0 | 0015 | 50 | 8 / 9 | not printed |
| 84 | 0688 | 40 | 9 / 10 | 3 targets + 1 kept value through 9 new values (two product hubs) |
So the small steps are (i) one new hub that serves two existing values, or (ii) a deep single-cone rebuild (5-6 new values).
Exhaustive search for (ii) from the full pool costs ~10^10 hash probes per program at 5 new values and ~10^13 at 6
(pool N ~ 160-230, ~3N backward and ~N^2 forward branches); (i) is cheap. I built (i).

## 2. The exact hub scan (src/hub.cpp, bin/hub; src/hlib.py driver)
Candidate = a NEW value h (hub) + chains of j-1 new values (j <= 2) from h to 1 or 2 existing values ("roots", any program
value, not only targets) that get a new derivation + the cheapest derivation of h itself from the kept pool with d <= 4 new
values (chains, and one tree join: product / sum of two new values). adds = d + sum(j - 1); removed = X(roots) = the values
that die when the roots no longer need their old derivations (exact liveness). Win if adds < removed.
Method: backward sets B1, B2 of every root (operands = all values that are not its descendants), sorted in 8 hash
partitions; equal values from two roots are hub candidates; gate by the exact pair table X(r1, r2); cost of h first with
the full pool (memo), then per root (bad = descendants + X), then exact with bad = descendants and X of both roots (up to 3
stored derivations per one-op value). Every reported exchange is a complete program: `hlib.apply` rebuilds the derivation
map, checks acyclicity and arithmetic, and counts the live values. Registers: `hlib.reorder` (old order, new values just
before their first user) + `research/round12/regwall/land.alloc` + `src/validate.py`.
Covered: every swap of the walk (d = 1, j = 1), the d2 lateral class, shared-hub rebuild, and all pair exchanges up to
adds = d + 2 <= 6. Not covered: 3+ roots, chains of 3 to a root, a chain step whose other operand is itself new (step 18),
single cones deeper than 4 new values (steps 24, 54, 108).
Cost: 3-6 CPU-s for a 150-170-value program (15-17 M backward entries, ~1.3 M gated pairs, 80-1,200 exact depth-3 searches);
programs of 200-260 values need 30-100 CPU-s at depth 4 (each depth-4 search ~2 s), so they were capped (`--cap4 12`,
`--time`), which leaves their depth-4 hubs mostly unsearched.

## 3. Results
Positive control: step 114 is reproduced exactly (the same 4 new values) in 5 CPU-s; set-level length 161 -> 160, valid.
| test (script, output) | states | CPU-s | states with a win |
|---|---|---|---|
| BEFORE programs of public steps, every 2nd of 152 (t_ctl.py, out/ctl.txt) | 76 (21 capped by time) | 897 | 1 (step 114 itself) |
| current store, random-like, length <= 185 (t_front.py store, out/front_rand_small.txt) | 110 (10 capped) | 404 | 0 |
| pool lineages at the store length, different set: rand / pure (out/pool_rand.txt, pool_pure.txt) | 31 / 70 | 138 / 48 | 0 / 0 |
| walk-made at-best plateau variants, 18 rand puzzles of <= 46 bits, 8 each (t_var.py, round 11 xcone `var/`) | 138 | 418 | 0 |
| pool lineages at store length + 1: rand / pure (EXC=1, out/pool1_*.txt) | 71 / 90 | 297 / 68 | 0 / 0 (no exchange of gain >= 1 at all) |
| 20 Nov programs of the 12 pure controls, 143 instructions of slack (t_desc.py) | 12 | 15 | 0 |
- Standing states: 0 of 349 at the store length (95% upper bound 0.86% per state), 0 of 161 at +1, 0 of 12 with 11% slack.
- States the public improved within days: 1 of 76 = 1.3% (95% interval 0.03-7%), 1 win per 15 CPU-min, and that win is
  the public step itself.
- The stock walk recovers ~70 of the 142 control instructions in 12 x 60 CPU-s from programs that contain NO exchange of
  this class: descent is by drift and uphill moves, not by a missed local exchange of <= 6 coherent values.
Density of exact exchanges per frontier state (6 random-like 40-bit programs, hub depth <= 2, `--lat 2`; t_kick.py):
net 0 (equal length): 3, 9, 33, 42, 19, 17; net +1: 555, 353, 828, 1,127, 625, 698 (ratio ~40x per level, so ~0.4 net -1
exchanges would be expected per state if the walk had not already removed them). Of 3,994 net +1 exchanges only 168 (4%)
remove a shared value (fan-out >= 2), none removes two.

Lateral walk (t_lat.py, scored_0010): 3 equal-length exchanges per state, each leaves Jaccard 0.98: not a lineage generator.

Coherent add-side kicks (t_kick.py; out/kick1.txt, out/kick_ban.txt): a net +1 exchange is applied (a complete valid
48-register program of length L + 1 with a new group of 2-4 values, shared-removing ones first), then a cold stock walk
(`--pu0 0.0005 --pu1 0.0002`, 3 CPU-s). 6 puzzles x 8 kicks:
| arm | back at L | whole new group kept | part kept | original shared values missing at the end, per returned run |
|---|---|---|---|---|
| no kick, same walk (18 runs) | 18 / 18 | - | - | 0.33-0.39 |
| kick | 47 / 48 | 0 | 21 | 0.28 |
| kick + the removed values banned (bin/tw_ban) | 6 / 48 | 0 | 3 | 1.0 (3 of the 6 with a shared value really replaced) |
The walk gets back to L by undoing the kick; with the undo banned it gets back in 12% of kicks.
Chain of banned kicks (t_chain.py, tabu 40, kicks that remove an original shared value only): scored_0010 1 accept in 85
kicks (319 CPU-s), scored_0023 1 in 61 (210 CPU-s): 1.4% accepts. Same as round 12 think E9 (1 in 80): a rigid value
costs at least one instruction even when its replacement group is supplied exactly.

## 4. Size versus class (t_size.py, out/size_small.txt)
Same harness as bigctl (its `bin/tw`, production flags, 20 Nov store programs from git 531da57, slack 5-25), but 12
random-like puzzles whose store program is 120-170 long (129-165; 20 Nov programs 142-180; Jaccard 20 Nov to today
0.10-0.15, i.e. as unrelated as in the large control): recovered 8 of 155 in 12 x 60 CPU-s = 40 per CPU-h (8 events, so
+-35%; 4 of 12 puzzles moved).
| control | recovered per CPU-h |
|---|---|
| pure, 89-128 long (BRIEF) | ~340-400 |
| random-like, 142-180 long (this) | 40 |
| random-like, 213-270 long (bigctl, patched engine) | 4.4 (1.6 on fresh runs) |
Two separate factors of ~9: class at equal size, and size within the random-like class.

## 5. CPU
About 1.5 CPU-h: scans 2,740 s (tables above), development and control runs of the scanner 820 s, kick / chain walks and
their scans 1,065 s, size control 720 s, Python (derivations, liveness, allocation) ~5 min. One process at a time, nice 15,
CPU-second budgets.

## 6. Files
- `PLAN.md` - ranked plan.
- `src/hub.cpp` (scanner), `src/hlib.py` (driver, apply, reorder), `src/s1.py`, `src/s2.py` (essential diffs),
  `src/t_ctl.py`, `t_front.py`, `t_var.py`, `t_desc.py`, `t_lat.py`, `t_kick.py`, `t_chain.py`, `t_size.py`,
  `src/tw_ban.cpp` (tw_gk + "values of --gfile that are absent are banned from proposals").
- `out/` (ignored by git): ctl.txt, front_rand_small.txt, pool_rand.txt, pool_pure.txt, pool1_rand.txt, pool1_pure.txt,
  var_rand.txt, kick1.txt, kick_ban.txt, chain1.txt, size_small.txt. `bin/`, `data/` ignored.
- Build: `g++ -O2 -march=native -std=c++17 -o bin/hub src/hub.cpp` (bin/hub2 is the same source with the LAT output; use
  one binary), `g++ -O3 -march=native -std=c++17 -o bin/tw_ban src/tw_ban.cpp`.
- Note: the store changed during the tests (scored_0026 165 -> 164 between two kick runs); nothing here wrote to it.
