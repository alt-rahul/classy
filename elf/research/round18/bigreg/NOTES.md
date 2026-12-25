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
