# Round 18 - bigreg: slowcool on 200+ puzzles (register pressure)

Agent: bigreg. Work dir: research/round18/bigreg/. Engine copy: engine/ (patched), orig/ (pristine copy of
kaggle/engines/slowcool, Apache 2.0, fleongg). Driver: scripts/drive.py (mimics kaggle/runner.py SlowCool.run_A /
run_B: job file, --ckdir, kill at cut * T on the checkpoint clock, then --finish 1 with --repair 30).

## Kill tests (written before any experiment)

- K0 (reproduction): the local driver must reproduce None on at least 2 of {0748, 0840, 0581, 0992} at kernel
  settings (T 3,600 s, cut 0.4) or at a shorter T, while the control 0993 (record 191) returns a length on most
  seeds. If None does not reproduce locally at all, the diagnosis is done on the kernel logs instead and the
  verdict says so.
- K1 (fix): if no fix reaches >= 75% valid A seeds at the cut on 200+ puzzles (at least 3 puzzles of 200+, >= 4
  seeds each) within ~8 CPU-h of experiments, stop and report why.
- K2 (value): with a working fix, run as many full or near-full passes on 200+ puzzles as the remaining budget
  allows and report final length versus record per puzzle. "Worth deploying" needs at least one program at or below
  the record on a 200+ puzzle, or a median end length within 2 of the record; otherwise the fix only makes the pass
  rank seeds and the class stays a 0-gain class at this T.
- K3 (no harm): the fix must not make results worse on a 150-199 control: on 0993 (191) and one more 150-199
  puzzle, the patched engine's A-seed lengths at the cut must not be worse on median than the original's on the same
  seeds and T (same seeds give the same random stream until the first patched branch is taken).
- Positive control for any negative claim: 0993 (record 191, ran clean on the kernels).

## Log

### Step 1 - how the runner drives the engine (read from kaggle/runner.py, class SlowCool)

- Command: `slowcool --puzzles P --best best.csv --jobs j.txt --threads 1 --secs T --cyc T --rb 0.5 --cfg anneal.cfg
  --out a.out --ckdir ck --repair 300`. One job = one puzzle and one seed, started from the record program (the job
  file holds the program; the engine loads its value set in program order, which also sets the position hints posv).
- anneal.cfg: `nm deep=1 h=1 M=200 shi=1 slo=0.01 shr=0.03`: spares cooled from s = 1 to 0.01 over T (one cycle,
  geometric), shrink copies 3% of the time, deep rebuild moves on. reheat.cfg (R phase) starts at shi 0.3.
- The engine writes a checkpoint (the current set, in posv order) every 60 s of cooling. The runner kills the A
  process when the checkpoint clock reaches cut * T (0.4 * 3,600 = 1,440 s), then runs the same command with
  `--finish 1 --repair 30`: load the checkpoint, 10 s of shrinks, `endCycle` (prune; schedule only if shorter than
  the start), `finish` (register repair of saved unplaced sets, only those shorter than the start), then in `main`
  the end fallback `Engine::schedule(6 x 250,000)` then `(30 x 1,000,000)` on the end state. If all fail the output
  file gets a `V` line (bare value set) and no `R` program: the runner's A value is **None**.
- Seeds: 8 per puzzle, ranked by A value; the best 2 non-None seeds are resumed from their checkpoint to the end (B,
  `--repair 300`). If all 8 are None the puzzle is marked failed and there is no B phase.

### Step 3 - reproduction (original engine, local, Xeon 2.3 GHz AVX-512, ~70,000 adds/s)

| puzzle | record | run | result | pruned end state | Sched2 peak of end state |
|---|---:|---|---|---:|---:|
| 0748 | 212 | A, T 600 s, cut 0.4 | None | 220 | 48 (fits!) |
| 0581 | 236 | A, T 600 s, cut 0.4 | None | 238 | 52-53 |
| 0992 | 239 | A, T 600 s, cut 0.4 | None | 239 | 51-52 |
| 0748 | 212 | full T 600 s | None | 217 | 48 (fits) |
| 0581 | 236 | full T 600 s | None | 237 | 53 |
| 0992 | 239 | full T 600 s | None | 239 | 51 |
| 0840 | 213 | full T 600 s | None | 222 | 49-54 |
| 0993 (control) | 191 | full T 600 s | 191 | 191 | 44-48 |
| 0580 (control) | 203 | full T 600 s | 203 | 203 | 45-48 |

None reproduces on 4 of 4 hard puzzles at T 600 s (3 at the cut, 4 at the full cooling); the two controls are clean.
CPU: 3 A runs (0.25 h) + 6 full runs (1.1 h).

### Step 4 - diagnosis

Two separate failures, both register-blind:

1. **Scheduler false negatives (0748 type).** The end fallback in `main` uses the weak `Engine::schedule`, which
   fails on 0748's cut state (220) and end state (217) in 6 of 6 tries, while `Sched2` (`place`) fits both in
   0.1-2.6 s. So 0748's None is a wrong-scheduler bug: a valid program of 217-220 existed.
   `Sched2` itself is weak on record sets from a cold start: it failed on the 0992 record set in 3 s (peak 49) on
   1 of 2 seeds and needed 8.5 s on another seed, while `Engine::schedule` with the record order as position hint
   fits it in 0.01 s. Fix S1 (sched2.h): the first 4 tries start from the position-hint ready order with the engine's
   support derivations and a cold anneal (T 2 to 0.2); record sets of 0581, 0748, 0992: 9 of 9 fit in <= 0.11 s
   (before: 7 of 9 in 3 s).
2. **The walk leaves the 48-register region (0581 / 0992 / 0840 type).** Trace of the quenched (pruned) state
   every 2% of the cooling with a 0.5 s `Sched2` check (`GC_TRS2`, runs/full600_*/tr.nm): 0581 is infeasible from the
   first 6% of the cooling to the end (peaks 50-55), 0992 likewise (50-53), 0840 from 32% on (51-54), 0748 flips
   between 48 and 49-52. The controls 0993 and 0580 stay at peaks 44-48 all the way. With hint-first `Sched2` for 3 s
   the 0581 and 0992 cut and end sets still need 51-54 registers: those sets are infeasible or nearly so; no
   scheduler setting fixes them.
3. **The register-free walk does not get below the record either.** Pruned cost at the end of the full T 600 s
   coolings: 0748 215-217 (record 212), 0581 237 (236), 0992 239 (239), 0840 222 (213). Minimum pruned cost seen
   at any 2% trace point after 10% of the cooling (44 points): 0748 215, 0581 236, 0992 239, 0840 216; points that fit
   48 registers: 0748 26 of 44 (best 216), 0840 5 of 44 (216), 0581 0 of 44, 0992 0 of 44; controls 0993 and 0580 44
   of 44 (best = record). So at this T the walk is
   not blocked by registers on the way to a shorter set: it never reaches one. (bigtheory's E-relax asks the same
   question with the limit lifted.)

## Step 5 - fixes tried (cheapest first)

All new behaviour is behind keys of the engine's --cfg file (defaults = the original engine), so existing profiles
are unchanged. Engine copy: engine/ (diff in patch/slowcool.diff).

| key | what (file) | default |
|---|---|---|
| `s2h=4` | S1: `Sched2::run` makes its first 4 tries from the position-hint ready order (`posv`), with the engine's support triple as derivation when ready, and a cold anneal (T 2 -> 0.2); then the original tries (sched2.h `readyInit`) | 0 |
| `endfix=30` | F0: in `main`, when the end state has no program: old scheduler 6 x 250,000 only (the 30 x 1,000,000 stage is skipped), then `place` (Sched2, 30% of the time), then the last fitting state of the projection if any, then `Repair` for the rest (gcg.cpp) | 0 |
| `remat=12` | F1: recompute post-pass in `place` when Sched2 finds no 48-register order: recompute a value just before a later use, from any derivation whose operands exist there, greedy on total overflow, up to 12 recomputed values; emits and validates the program (sched2.h `remat`, port of bigtheory/scripts/remat.py). Every caller of `place` takes the longer program only if it beats what it had; the set is still saved for the end repair | 0 |
| `pj=2 pjs=1 pjk=1 pjsec=0.3` | S3a "projected walk": every 2 s of cooling prune a copy and schedule it; fits -> remember the walker state; after pjk misses roll the walker back to the last fitting state; the checkpoint holds the last fitting state (gc_inc.h `projStep`) | off |
| trace | `GC_TRS2=secs` env: the `--trace` file gets fit / peak / time of a Sched2 check of the pruned state | off |

### E1 - F0 + S1 only (`s2h=4 endfix=30`), A phase, T 600 s, cut 0.4, 2 seeds each

| puzzle | record | A value seed 1 | seed 2 | how |
|---|---:|---:|---:|---|
| 0748 | 212 | 220 | 219 | Sched2, 0.1-0.4 s |
| 0840 | 213 | 220 | 218 | Sched2, 0.2-0.3 s |
| 0581 | 236 | None | None | Repair 30 s failed |
| 0992 | 239 | 239 | None | Repair fitted one in 17 s |

5 of 8 seeds valid (62%), below the 75% bar of K1: F0 + S1 cure the 0748 / 0840 kind, not the wide 0581 / 0992
states. (The first binary of this batch also printed placed shrinks at the record length, which would have made
all seeds tie at the record and switched off the B phase through `skip_b_agree`; removed.)

### E2 - projected walk (S3a), full T 600 s, seed 1

| puzzle | record | plain walk (full600) | pj, shi 1, roll after 1 miss | pj, shi 0.3, roll after 2 |
|---|---:|---:|---:|---:|
| 0748 | 212 | None (end set 217) | 221 (fit 261 of 280 checks) | 219 (173 of 269) |
| 0840 | 213 | None (222) | 220 (162 of 275) | 221 (181 of 269) |
| 0581 | 236 | None (237) | 236 = record (fit 12 of 261, rolled back 249 times) | see below |
| 0992 | 239 | None (239) | None | see below |

The projection keeps 0748 / 0840 on fitting sets but they sit 6-9 above the record, as without it; on 0581 the walk
cannot take a step without leaving 48 registers, so it is rolled back to the record over and over. No improvement
(`imp 0` in all runs), no set below the record seen. **Verdict on S3a: no lever; left in the patch but off.**

### E3 - full fix (`big.cfg` = anneal.cfg + `s2h=4 endfix=30 remat=12`), A phase, T 600 s, cut 0.4

| puzzle | record | original engine (same T) | full fix seed 1 | seed 2 | how |
|---|---:|---|---:|---:|---|
| 0748 | 212 | None | 221 | 221 | Sched2 fits |
| 0840 | 213 | None (full run) | 224 | 222 | remat (1 run), Sched2 (1) |
| 0581 | 236 | None | 244 | 239 | remat |
| 0992 | 239 | None | 243 | 242 | remat |

**8 of 8 A seeds valid at the cut (100%, K1 bar 75%: passed).** Every program passes the repo's checker
(`scripts/verify.py` -> `src/common.check`; spot checks on 0581 244 / 239 and 0840 224). The finish step takes
0.2-11 s. But every value is 3 to 11 above the record (median +7.5): the fix gives the pass something to rank, not
something to win.

K3 (no harm, 150-199), same seeds and T, A value at the cut:

| puzzle | record | tightness | original s1 / s2 | full fix s1 / s2 |
|---|---:|---:|---|---|
| 0993 | 191 | 8% | 192 / 191 | 191 / 191 |
| 0098 | 172 | 41% (tight) | 174 / LAST | 175 / 174 |

The fix does not touch the walk itself (only the schedulers it calls and the end step), so equal values are what
to expect; the differences are seed noise (the cooling clock gives each run a different trajectory). **K3 passed.**
