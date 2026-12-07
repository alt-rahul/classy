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
(filled in below as runs finish)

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
