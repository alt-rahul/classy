# Round 12 proxy - shared-layer turnover proxy for engine variants (7 Dec)

Task: a cheap proxy P(variant, puzzle) from visited-state dumps that ranks engine variants like their win counts
(validation on the 20 Nov / 28 Nov controls, kill test <= 2 CPU-h), then tw_rex vs stock on four random-like frontier
programs of length >= 200, then (if anything is positive) a prototype.

## Definitions (fixed before the validation runs)
- Dumps: every 0.02 CPU-s the engine writes the current value set (`D t cost best values`), plus `W`/`P` (set and
  program) at each new best. Engines: `src/tw_px.cpp` (tw_inst search + accept flags + `--g1`; built by
  `src/mk_twpx.py` from `accept/src/tw_acc.cpp`), `src/tw_fpx.cpp`, `src/twspare_px.cpp`, `src/tw_rexpx.cpp`
  (production fast engines from `kaggle/engines/tri/`, built by `src/mk_fast.py`; search unchanged, only clock
  reads and writes added; tw_rexpx tags `D<k>` with the ladder position of the replica that is running).
- Reference ("incumbent"): the start program until the first new best, then the newest best (W set + P program).
- Shared values of a program: computed, non-target values with fan-out >= 2 (the definition of think/winshared.py,
  where 41% of public steps replace >= 10). On 0010 / 0002 frontier: 91% / 95% of them are in the think agent's
  empirical rigid set (`rig_check.py`).
- Per snapshot: excess = cost - best, rep = number of the incumbent's shared values missing, J = Jaccard (non-start
  values) to the incumbent.
- Primary proxy P = distinct snapshot states per CPU-s with excess <= 1 and rep >= 5 (`inc_e1_k5`). Secondary:
  e0 / k10 versions, J < 0.65 at excess <= 1, occupancy. On the frontier (no wins) the incumbent is the start, so P is
  exactly "states within +1 of the start length that replaced >= 5 of the start's shared values".
- Tools: `pxan.py` (dump -> rows), `runq.py` (queue, <= 2 workers, nice 15, analyses and deletes each dump),
  `pxsum.py` (tables), `known.py` (known win counts from other agents' logs).

## Results

### Pre-registered proxy list (written 16:20, after one puzzle of stock / rb0 only)
First look (20 Nov 0071, stock vs no-rebuild): on the stale programs the hot phase melts the whole program (J to the start
0.2 after 10 s; 45 of 54 start shared values gone), and between wins the walk sits at excess <= 1 in states that share only
~30% of values with the incumbent. The no-rebuild walk (18 wins known) spends MORE time far and low than stock (1,016 vs
502 qualifying snapshots on 0071). So "far and low" alone may not predict wins; diversity of the far-low states may.
Candidates (all at excess <= 1 relative to the current best, distinct snapshots, per CPU-s), fixed now:
- P1 `inc_e1_k5` (primary, the task's definition), `inc_e0_k5`, `inc_e1_k10`;
- `reg_sh`: P1 states whose replaced-shared signature differs in >= 5 values from every earlier counted signature
  of the same incumbent (number of distinct shared-layer replacements reached);
- `reg_full`: states at excess <= 1 that differ in >= 10 values from every earlier counted one (low-level novelty);
- `occ_e0`: snapshots at the best level.
Verdict rule: Spearman rho of the proxy against known win counts over the variants; PASS if rho >= 0.7 for the
primary (or, stated as such, for a secondary) and the tiers that win counts separate (~70 / ~45 / ~16) are separated.

### Interim (2 of 6 puzzles, 17:00): primary is negative
- 20 Nov: Spearman of P1 (`inc_e1_k5`) with known wins -0.37 (6 variants); the literal start-relative version
  (`st_e1_k5`) +0.83, but on stale programs it counts progress below the start (circular). 28 Nov: P1 -0.20.
- Failure mode seen in the rows: weaker-descent variants (no rebuild, no deep step) sit for tens of seconds in one far
  basin at excess <= 1 (e.g. 28 Nov 0071 g2: 1,112 qualifying snapshots but only 5 distinct shared-replacement
  signatures) without winning; stock makes hotter excursions and returns near the incumbent.

### Validation (kill test) - final: KILL
Runs: 6 variants x 6 puzzles (0071 0385 0686 0778 0831 0895) x 60 CPU-s, seed 1, on both controls (72 runs, 72 CPU-min),
engine `bin/tw_px` (tw_inst search). Known win counts (12 puzzles x 60 s, seed 1, other agents' runs, independent of
these): stock 69.3 (76 / 72 / 60), ccap4 66, ccap2 46, g2 (no deep step) 43, rb0 (no rebuild) 18, g1 (rebuild with one new
value only) 15. My own runs reproduce that order (own wins 26 / 26 / 23 / 24 / 4 / 5 on 6 puzzles; Spearman with known 0.87).

Spearman rho of each proxy (sum over the 6 puzzles, per CPU-s) with the known wins (`valid.py`; bootstrap over puzzles,
`boot.py`, 90% interval):
| proxy | 20 Nov | 28 Nov |
|---|---|---|
| P1 `inc_e1_k5` (primary: excess <= 1, >= 5 shared replaced) | **-0.77** [-0.77, -0.31] | **-0.37** [-0.66, +0.31] |
| `inc_e1_k10` | -0.77 | +0.49 |
| `inc_e0_k5` | -0.49 | +0.21 |
| `reg_sh` (distinct shared-replacement signatures) | +0.54 [+0.37, +0.60] | +0.58 [-0.12, +0.60] |
| `reg_full` (novel low states) | +0.20 | +0.26 |
| `occ_e0` / `occ_e1` (time at best / best+1) | -0.71 / -0.71 | -0.66 / -0.77 |
| literal start-relative `st_e1_k5` | +0.94 (counts progress below the start: circular) | -0.37 (= P1, no wins) |
- Verdict: KILL. The primary is clearly negative on the 20 Nov control and negative on the 28 Nov control. No secondary
  reaches the pre-registered 0.7; the best (`reg_sh`) only separates the no-rebuild / one-value-rebuild tier from the rest
  and puts ccap2 and g2 (~45 wins) above stock (~70) on both controls. The literal "start length / start's shared values"
  version is +0.94 on 20 Nov only because it counts states below the start that the winning walks reach (wins in disguise);
  on 28 Nov, where nobody wins, it equals P1 (-0.37).
- Pairwise check (`cpu_need.py`): of the 12 variant pairs whose known wins differ by >= 1.4x, P1 orders 17% (20 Nov)
  and 42% (28 Nov) correctly at 6 CPU-min per variant (worse than a coin); `reg_sh` 75% / 75%. Win counts on the stale
  control order them better at the same CPU (Spearman 0.87 at 6 CPU-min per variant). So there is no CPU budget at which
  the proxy separates what win counts separate.
- Why (`fail_mode.py`): the count is dominated by time spent at excess <= 1, and that is anti-correlated with winning.
  Stock sits at mean excess 3.5-3.7 and is at excess <= 1 only 12-14% of the time; the weak-descent variants (g2, rb0,
  g1) sit there 23-38% of the time, mostly in one far basin they cannot descend from (g2 on 28 Nov 0071: 1,115
  qualifying snapshots, 5 distinct shared signatures, 0 wins). "Far from the incumbent at low cost" is easy for a walk
  that cannot descend; it is not what produces wins. Per-puzzle counts are also heavy-tailed (stock 28 Nov:
  12 / 7 / 264 / 21 / 190 / 274 qualifying snapshots).

### Frontier: tw_rex vs stock on four random-like programs of length >= 200 (descriptive only; the proxy is killed)
Picked with `mk_front.py` (class 'rand', length >= 200 in store/best.json, 132 candidates, random.seed(12)): 0209 (210,
50-bit independent), 0511 (228, 60-bit), 0719 (239, 60-bit), 0939 (207, 60-bit, shared family in a random-like block).
150 CPU-s per run, seed 1, fast engines with dumps: `tw_fpx` (production triwalk, `--rb 0.85 --deep 0.4 --pu0 0.02
--pu1 0.0005`) vs `tw_rexpx` (tw_rex_fast, the `tasks` profile args: 6 replicas, pUp 3e-4..3e-2, adaptive). 20 CPU-min.
`front_sum.py`:
| program | shared values | P1 stock / rex | at best level (e0, k5) | distinct shared signatures | max shared replaced at excess <= 1 | at any excess |
|---|---|---|---|---|---|---|
| 0209 | 91 | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 3 | 6 / 8 |
| 0511 | 104 | 10 / 24 | 0 / 0 | 1 / 2 | 5 / 6 | 10 / 10 |
| 0719 | 100 | 89 / 135 | 1 / 15 | 7 / 8 | 9 / 10 | 14 / 17 |
| 0939 | 90 | 0 / 36 | 0 / 0 | 0 / 2 | 4 / 6 | 16 / 15 |
- 0 wins in all 8 runs. tw_rex does reach states within +1 of the start length that replaced >= 5 of the start's shared
  values (3 of 4 programs; 195 snapshots vs 99 for stock; 12 vs 8 distinct signatures; >= 10 replaced only on 0719, 2
  snapshots). Its cold replicas (ladder 0-1) sit at excess <= 1 33-73% of the time, which is exactly the occupancy effect
  that made the proxy anti-correlated with wins on the controls, so this is not evidence that tw_rex wins more.
- On 0209 the shared layer is rigid at every temperature both engines visit (stock up to +19: at most 6 of 91 shared values
  replaced; tw_rex's hottest replica, mean +10, at most 8). On 0719 / 0939 the hot phase does turn over 14-17 shared
  values, but the walk returns to within +1 with at most 4-10 replaced.

### Batch 2 (20 Nov control, 6 puzzles x 60 CPU-s, seed 1)
- Two more variants with known counts (pfloor002 75, ccap8 60): with 8 variants P1 rho = **-0.64** (bootstrap 90%
  [-0.81, -0.24]); `reg_sh` +0.52; the circular start-relative version +0.90. Verdict unchanged: KILL.
- Direct win-count A/B of the fast production engines at equal CPU (wins, not proxy): fast stock (`tw_fpx`) 37, tw_rex
  (`tw_rexpx`, tasks-profile args) 25, tw_spare (`twspare_px`, `--spare 40 --shrink 0.3 --rb 0.85 --deep 0.4`) 16
  (per puzzle: stock 6/4/3/15/3/6, rex 4/3/3/7/4/4, spare 3/2/2/9/0/0). tw_rex 0.68x stock, tw_spare 0.43x
  (noise about +-6 per arm). Caveat: 60 s is far below tw_rex's design length (1800 s; each replica gets 10 s and the
  ladder never anneals), so this is not a verdict on tw_rex in production, but it is no support for it either.
  (tw_inst-based stock in the same setting: 26; the fast engine does ~2x the work per CPU-s.)

## Verdict and what it means
- KILL: the shared-layer turnover proxy (states within +1 of the best that replaced >= 5 of the incumbent's shared values,
  per CPU-s) ranks engine variants against their win counts with Spearman -0.77 / -0.64 (20 Nov, 6 / 8 variants) and -0.37
  (28 Nov, 6 variants). No secondary reaches 0.7 on both controls. It is dominated by time spent at low excess, which
  weak-descent walks have more of. A count of states cannot see descent ability, and descent ability is what separates
  the variants with known win counts.
- No CPU budget makes it separate what win counts separate (P1 orders 17-42% of the >= 1.4x pairs correctly at 6 CPU-min per
  variant; wins on the stale control give Spearman 0.87 with the known counts at the same 6 CPU-min).
- Practical consequence: for variants of the same moves (acceptance, schedule, replica exchange) the 20 Nov control is
  already a cheap, reliable A/B (6-12 CPU-min per variant per seed); what is not known is whether its ranking transfers
  to the frontier. A state-statistic gate does not answer that question.
- tw_rex on the frontier (descriptive): reaches states within +1 that replaced >= 5 shared values on 3 of 4 programs
  (max 10 of 100 on 0719; 15 such snapshots at the best level there), stock on 2 of 4 (max 9); 0 wins for both. Not a
  prototype trigger: the proxy is killed, and on the stale control tw_rex wins less than stock at equal CPU (25 vs 37).
- No prototype built (step 4 needs a positive tw_rex or a valid proxy). No strictly shorter program found; `found/` empty.

## CPU used
Engine runs: 110 completed (102 x 60 s on the controls, 8 x 150 s on the frontier) = 122 CPU-min, plus ~5 CPU-min of
runs aborted while adding set storage, plus ~5 CPU-min of analysis: about 2.2 CPU-h (validation part ~1.5 CPU-h). Two
workers at nice 15 at most.

## Files
- `src/mk_twpx.py` -> `src/tw_px.cpp`; `src/mk_fast.py` -> `src/tw_fpx.cpp`, `src/twspare_px.cpp`, `src/tw_rexpx.cpp`
  (build: `g++ -std=c++17 -O3 -march=native -o bin/NAME src/NAME.cpp`; binaries in `bin/`, git-ignored).
- `pxan.py`, `pxlib.py`, `pxnov.py` (proxy computation), `runq.py` + `jobs_*.txt` (queues), `pxsum.py`, `valid.py`,
  `boot.py`, `cpu_need.py`, `fail_mode.py`, `front_sum.py`, `known.py`, `mk_front.py` (frontier inputs in `inputs/`),
  `rig_check.py` (shared vs empirical rigid), `e6check.py` (think E6/E7 dumps: max shared replaced at excess <= 1 is
  2-4 on random-like frontier programs).
- `runs/CONTROL/VARIANT/s1/`: engine logs and outputs (small); per-run snapshot rows and sets in `*.npz` (git-ignored,
  33 MB in total).
