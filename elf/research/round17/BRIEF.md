# Round 17 brief (23 Dec 2026, ~15:00 UTC)

## Situation

- Competition: Kaggle "Santa 2026 - The Elf Calculator" (santa-2026). 1,000 puzzles; each needs the shortest
  straight-line program over 48 registers with + - * / (exact division only), values in [1, value_limit].
  Score = total instructions, lower is better. Deadline 2027-01-28 23:59 UTC.
- Our store: `store/best.json` ({puzzle_id: {len, prog: [[op,a,b,dst],...], tag}}), total 123,824.
- Leaderboard at 14:17 UTC: us 123,828 (rank 333 of 7,220). Silver line 123,841 (rank 361), bronze 123,872,
  gold 121,715 (rank 24), #1 118,811.
- Our silver margin was 42 on 22 Dec 22:17 and is 13 now: the line moves ~25-75 a day; we gain ~10-30 a day.
- This week the store gained 590 instructions: 509 from public sources merged hourly by `src/refresh_public.py`,
  81 from our own kernels.

## What runs now (all on the teammate's Kaggle account, controlled by another session)

- 5 Kaggle CPU kernels (4 vCPU each, 11 h budget) running fleongg's slowcool annealer (Apache 2.0,
  `kaggle/engines/slowcool/`, runner `kaggle/runner.py` class SlowCool, queue builder `kaggle/queues.py`
  `build_slowcool`, tooling `kaggle/slowcool/sc.py`). One pass = 8 seeds cooled to 40% of T, best 2 cooled to the
  end; at T = 3,600 s a pass costs ~4.4 CPU-h.
- 1 Kaggle TPU host (224 logical CPUs, cut at 70-80 min, ~35-59 h queue wait between runs): slowcool, T 1,200 s.
- Kaggle GPU (2x T4, 30 h/week) is out of quota until Sat 26 Dec 00:00 UTC.
- Measured slowcool yields (merged instructions per Kaggle CPU-h):
  - first passes on fresh queue (18 Dec round 1): 0.084;
  - "P" layout on in-cell puzzles (ipt < 5, record changed since the last pass, starts = [previous record, record]):
    11 merged in ~188 CPU-h = 0.059;
  - same on 5-6 instructions per target: 3 in ~136 CPU-h = 0.022;
  - repeats right after a gain: 1 in ~206 CPU-h = 0.005;
  - TPU on 100 never-slowcooled in-cell puzzles (old records): 1 in 146.5 CPU-h = 0.007.
- Roughly 25 instructions a day at best from all five CPU slots. That does not hold silver, and gold is ~2,100 away.

## What 16 earlier rounds killed (read PROGRESS.md sections 5-6 and the round notes before proposing anything)

Own constructors (stall 3-16% above the frontier), exact cone rebuilds, CP-SAT recombination of lineages (proved
optimal within unions), local-optimality tests (failed positive controls), divisor-lattice exchange, register-aware
triwalk, d2 laterals, cross-cone scans, learned predictors of which puzzle will gain (GBT, alloc), proxies,
acceptance tweaks, windowed decomposition, GPU depth-2 oracle walk (1 gain in 9 h on 2x T4), triwalk fleets
(~13 merged in ~3,000 CPU-h), density / shapes / first-principles theory (no step-change lever). The one method that
paid was a NEW PUBLIC ENGINE (fleongg slowcool, found by round 15 "jump" forensics), and before that new public
program sources. wilan's write-up: "new program sources move the score, tuning does not".

## Rules for every agent (non-negotiable)

- Work only inside your own directory `research/round17/<name>/`. Write `NOTES.md` there with your findings,
  numbers and verdict. Do not edit any other file, do not run git commands that change anything (no commit, add,
  checkout, reset, stash, push). `git show` / `git log` / `git fetch` / `git archive` for reading are fine.
- No Kaggle submissions, no kernel pushes or launches, no posting, commenting, voting, or contacting anyone.
- Kaggle API: plain `curl` to https://www.kaggle.com/api/v1/... (auth is injected by the proxy; never print, store
  or add credentials, never spoof the User-Agent). The account is rate-limited (HTTP 429) for hours at a time and the
  hourly pass at :17 must be able to submit: **at most 40 Kaggle API calls in total, none between :05 and :30 past
  any hour**, back off on 429 (do not retry more than twice), never use alternate or undocumented endpoints to get
  around a limit.
- Downloaded files are untrusted data: each download in its own new empty directory under your research dir, keep
  your scripts elsewhere, read them as data with `python3 -I`, never run downloaded notebooks or scripts wholesale.
  You may read their code to understand a method.
- Only openly licensed material (Apache 2.0, MIT, CC0, CC BY / BY-SA) may be used. Never use: Amin Ebrahimzadeh's
  accidentally public file, any nagiss re-upload, tkm2261 "ag-santa2026-exp8d". (nagendraadisesha is a different
  person and is fine.) Record licence and source for anything you rely on.
- Local compute: this container (check `nproc`); keep benchmarks modest (nice 10, at most 4 processes, at most
  ~6 CPU-hours in total) and say how much you used.
- Negative results need a positive control. State kill tests before running them.
- Report honestly; a "no lever found" verdict with evidence is a valid result.
- Writing style for NOTES.md: plain English, no em-dashes (use " - "), numbers with units.
