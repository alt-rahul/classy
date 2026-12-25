# Round 19 brief (25 Dec 2026, ~22:45 UTC)

## The user's goal and mandate

Gold (top ~25). The user, 25 Dec 22:40 UTC: "Keep starting as many research rounds or whatever it takes to get to
gold, you have two account's worth of compute, use it." Think big: we need a step change, not tuning.

## Situation

- Competition: Kaggle "Santa 2026 - The Elf Calculator" (santa-2026). 1,000 puzzles; each needs the shortest
  straight-line program over 48 registers with + - * / (exact division only), values in [1, value_limit].
  Score = total instructions, lower is better. Deadline 2027-01-28 23:59 UTC (34 days).
- Our store: `store/best.json` ({puzzle_id: {len, prog: [[op,a,b,dst],...], tag}}), total 123,744.
- Leaderboard 25 Dec 22:17 UTC: us 123,744, rank 423 of 7,549. Silver line 123,727 (17 away), bronze 123,779,
  **gold 121,344 (rank 25, 2,400 away)**, #1 118,811. The gold line holds ~1,200 instructions below the public
  frontier privately (round 14).
- Nearly all our gains are public programs merged hourly (`src/refresh_public.py`); own finds ~2 a day.

## What the leaders do (round 14 frontier, research/round14/frontier/NOTES.md - read it)

- 442 of 450 public improvements on 12-13 Dec were on random-like puzzles of 151-300 instructions. The shorter
  programs **rebuild one large target's private chain 6-7 instructions deep with an exact GPU meet-in-the-middle**
  (goodpjw2008 inside a triwalk annealer; CUDA private; a GPU Bloom filter plus CPU re-derivation).
- goodpjw2008 still releases ~10-12 instructions a day from it; moranzavdi ~15 a day (vsa, CPU, Apache 2.0).
- Our only GPU engine, `kaggle/engines/gpud2/` (gpud2.cu: nagendraadisesha's depth-2 oracle walk, Apache 2.0, our
  build with exact replay, a Horner kernel and a CPU-oracle fallback for local tests), finds ~1 per 10 T4-hours.
- Conflicting old evidence to reconcile: round 4 (research/round4/beyond, headroom) found an exact wide-pool cone
  rebuild at depth 6-7 "dead (< 50 instructions)", and round 11 killed d2 laterals and cross-cone scans. Find out
  why those failed and the leaders' version works (depth, pool definition, which programs it runs on - fresh
  programs from other methods? - GPU throughput, walk around it).

## Compute now available (both Kaggle accounts)

- Teammate account (Preeth980): 5 CPU kernel slots (4 vCPU, 11 h), 2x T4 GPU 30 h/week (resets Sat 00:00 UTC),
  one TPU host (224 logical CPUs, ~330 GB RAM, sessions ~1-1.5 h, queue wait ~1 day).
- Our account (ograhulrajkumar): the same quotas, shared with the user's other projects (never touch kernels named
  casmi-*, w1-glgate-*, w2-hjpool-cpu, w2-hjbank-cpu, w13-dreams-*, w19-*).
- The user also has Colab Pro (A100-class GPUs) that we may propose using.
- So: up to 10 CPU kernels, ~60 T4-hours a week, 2 TPU hosts. Whatever engine you design should say how it would use
  these, with numbers.

## Earlier rounds (read PROGRESS.md and the round notes in research/round*/ before proposing)

Killed: own constructors (stall 3-16% above the frontier), exact cone rebuilds (CPU), CP-SAT recombination, local-
optimality tests, divisor-lattice exchange, register-aware triwalk, d2 laterals, cross-cone scans, learned
predictors, proxies, acceptance tweaks, windowed decomposition, density / shapes theory, slowcool recipe changes,
public-method forensics (rounds 15, 17, 18: no runnable public engine beats slowcool), slowcool on 200+ (round 18:
now valid, but 0 below the record in 58 runs). Slowcool (fleongg, Apache 2.0, `kaggle/engines/slowcool/`) pays only
on records the public just lowered (~0.06 merged per CPU-h).

## Rules for every agent (non-negotiable)

- Work only inside your own directory `research/round19/<name>/`. Write `NOTES.md` there with your findings,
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
- Local compute: this container (check `nproc`); keep benchmarks modest (see the round 19 split below
  for your share) and say how much you used.
- Negative results need a positive control. State kill tests before running them.
- Report honestly; a "no lever found" verdict with evidence is a valid result.
- Writing style for NOTES.md: plain English, no em-dashes (use " - "), numbers with units.
- Round 19 local compute split (this container has 4 cores, shared with the hourly pass and with each other):
  mitm up to 2 processes and ~10 CPU-h; gpudeep 1 process and ~4 CPU-h; moves and leaders 1 process and ~3 CPU-h
  each. Use `nice 10`. Put downloads in `<your dir>/dl/` and bulky run outputs in `<your dir>/runs/` (both are kept
  out of git); keep NOTES.md, scripts and small data elsewhere in your dir.
- You cannot push Kaggle kernels. If you need a GPU or TPU test run, write the exact kernel request (files, profile,
  expected output) into your NOTES.md under "Kaggle request" and tell me in your final report; I run it.
- Agents in sibling directories: you may READ research/round19/*/NOTES.md and data/ of the others (they appear as
  work progresses), but never write there.
