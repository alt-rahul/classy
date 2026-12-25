# Round 18 brief (25 Dec 2026, ~15:40 UTC)

## Situation

- Competition: Kaggle "Santa 2026 - The Elf Calculator" (santa-2026). 1,000 puzzles; each needs the shortest
  straight-line program over 48 registers with + - * / (exact division only), values in [1, value_limit].
  Score = total instructions, lower is better. Deadline 2027-01-28 23:59 UTC.
- Our store: `store/best.json` ({puzzle_id: {len, prog: [[op,a,b,dst],...], tag}}), total 123,754.
- Leaderboard 25 Dec 15:17 UTC: us 123,754, rank 427 of 7,520, **16 outside silver** (silver 123,738 at rank 376,
  bronze 123,788, gold 121,344 at rank 25, #1 118,811). On 23 Dec we were 15 inside silver. In the last 5 h the
  silver line moved 6, gold 110, us 1. Nearly all our recent gains are public programs merged hourly by
  `src/refresh_public.py`; our own kernels found ~1 a day this week.
- The goal is gold; silver defence is the floor. We need a NEW SOURCE of private finds worth tens of instructions
  a day, not tuning.

## What runs now (teammate's Kaggle account, controlled by another session; do not touch it)

- 5 Kaggle CPU kernel slots (4 vCPU, 11 h each), currently idle for lack of targets. They run fleongg's slowcool
  annealer (Apache 2.0, `kaggle/engines/slowcool/`, runner `kaggle/runner.py` class SlowCool, queue builder
  `kaggle/queues.py`, tooling `kaggle/slowcool/sc.py`). One pass = 8 seeds cooled to 40% of T, best 2 cooled to
  the end; T = 3,600 s, ~4.4 CPU-h a pass. Only first passes on records that public sources just lowered still pay
  (~0.06 merged per CPU-h); every other class tested this week returned 0 (near misses 0 in 136 CPU-h, gap puzzles
  1 in 27 passes, repeats).
- GPU (2x T4, 30 h/week): a gpud2 run (`tasks_gpud2b`, 95 random-like puzzles of 100-149 instructions) is running
  now, results ~19:00 UTC. TPU host: one slowcool run queued.

## The 200+ problem (the lead for this round)

- 120 puzzles have records of 200 or more instructions: 61 at 200-224, 43 at 225-249, 16 at 250-299 (26,916
  instructions in all, 22% of the score). Slowcool has never produced anything on them: at T 3,600 s its A seeds
  return None on 13% of seeds at records 175-199, 80% at 200-224 and 100% at 225+ (fleet stats; 0748 212, 0840
  213, 0581 236, 0992 239 were 8 of 8 None; 0580 203 and 0993 191 ran clean). The engine works on value sets and
  turns them into a <= 48-register program with its scheduler (`engine.h` schedEmit, `sched2.h`, `repair.h`); None
  means no 48-register schedule was found. goodpjw2008's public notebook says "88% of 200+ programs need all 48
  registers at some step; the periodic 48-register check fails on 86-100%".
- Public 200+ improvements so far came mainly from azusa's 22 Dec batch release (no code). If we can search these
  puzzles and others cannot, every find is private.
- Published per-puzzle best lengths (from another team) are in `research/round17/forensics/data/gaps.json`
  ({'gap': {...}, 'best': {...}}; remaining gap = store len - best).

## What 17 earlier rounds killed (read PROGRESS.md and the round notes in research/round*/ before proposing)

Own constructors (stall 3-16% above the frontier), exact cone rebuilds, CP-SAT recombination of lineages, local-
optimality tests, divisor-lattice exchange, register-aware triwalk, d2 laterals, cross-cone scans, learned gain
predictors, proxies, acceptance tweaks, windowed decomposition, GPU depth-2 oracle walk (1 gain in 9 h), triwalk
fleets (~13 in ~3,000 CPU-h), density / shapes theory, slowcool recipe changes (round 17 scdata: no 2x recipe),
public-method forensics up to 23 Dec 16:45 (round 17 forensics: no runnable public method beats slowcool; read
research/round17/forensics/NOTES.md). What paid: a new public engine (fleongg slowcool) and new public program
sources.

## Rules for every agent (non-negotiable)

- Work only inside your own directory `research/round18/<name>/`. Write `NOTES.md` there with your findings,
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
- Local compute: this container (check `nproc`); keep benchmarks modest (see the round 18 split below
  for your share) and say how much you used.
- Negative results need a positive control. State kill tests before running them.
- Report honestly; a "no lever found" verdict with evidence is a valid result.
- Writing style for NOTES.md: plain English, no em-dashes (use " - "), numbers with units.
- Round 18 local compute split (this container has 4 cores, shared with the hourly pass): bigreg up to 3
  processes and ~12 CPU-h; bigtheory and newpub 1 process and ~2 CPU-h each. Use `nice 10`.
- Another agent may be working in a sibling directory; do not read or depend on files there unless this brief
  says so.
