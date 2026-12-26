# Round 19 - mitm: exact meet-in-the-middle single-target rebuild

Agent: mitm (Opus). Work dir: research/round19/mitm/. Nothing outside this directory is changed; no git writes, no
Kaggle calls, no submissions.

## Problem as built here (written before the experiments)

- Input: a valid program (store format) and one value X of it (a target or an intermediate).
- Cut C(X) (scripts/progdag.py): X plus every value that becomes dead when X's own instruction is dropped, with the
  program's derivations (the maximum fanout-free cone). Freed = |C(X)| instructions.
- Pool P(X): starting values plus every needed value outside C(X) and outside desc(X) (values that depend on X, so no
  cycle can form). The rebuild may read any pool value at any point; the scheduler places the chain afterwards.
- Search: the fewest new instructions k (all new values form a tree over pool leaves) that produce X from P(X).
  Gain = |C(X)| - k. A gain needs k <= |C(X)| - 1, so the search depth for X is |C(X)| - 1.
- Splice: program minus C(X) plus the new chain, then a value-set prune (any other value that is no longer needed goes
  too), then a 48-register schedule, then `common.check` (the referee, src/validate.py).

Cut sizes on today's records of 150-300 instructions (335 programs, 64,073 values; progdag.py): 1: 42,813,
2: 11,081, 3: 5,186, 4: 2,763, 5: 1,445, **6: 616, 7: 168, 8: 1**. So a one-shot rebuild on our records needs exact
depth 5 on 616 cuts and depth 6 on 168; depth 7 on one.

## Kill tests (written before any experiment)

- K1 correctness: on planted chains (random pool from a real program, random tree of k = 1..6 new instructions) the
  engine finds a chain of cost <= k in 100% of cases inside its stated coverage; every reported chain replays exactly;
  every spliced program it writes passes `common.check`. Fail = fix before anything else.
- K2 rediscovery (the brief's kill test, refined): positive controls are historical improvements that are exactly one
  single-target rebuild of an older program (scripts/controls.py from `git log -- store/best.json`, and the "moves"
  agent's controls.json when it appears). The engine, run on the OLD program with no hint of X, must rediscover a
  gain on at least half of the depth-5+ controls within the per-puzzle time a T4 or a TPU host could afford: 10 CPU-min
  per program here for depth <= 5, and for depth 6-7 a projected <= 60 s per X on one T4 (or <= 10 s per X on a TPU
  host). If not, the private-yield case fails and NOTES.md says why (shape outside coverage, pool definition,
  registers, or cost).
- K3 yield on today's records: one-shot exact search of every cut of size >= 6 (depth |C| - 1) on the 150-300
  records, as far as the CPU budget allows. Any valid program shorter than the record goes to finds/. Expected ~0 (the
  public says one-shot depth-6 scans are exhausted); 0 here only means "nothing left one-shot", not "engine useless".
- K4 throughput: time per X against depth 3..7 on real pools. If exact depth 6 needs more than ~1e11 hash probes per
  X (more than ~60 s on a T4 at ~2e9 probes/s), an exact depth-6/7 GPU walk is not affordable on our quota and the
  scaling plan must fall back to restricted shapes (what the leaders do).
