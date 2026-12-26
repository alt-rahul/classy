# Round 20 - ideas: what have we not tried, and can anything give 50+ private instructions a day?

Agent: ideas (Fable). Work dir `research/round20/ideas/` only. No git writes, no submissions, 0 Kaggle API calls, no
downloads. Local compute: under 0.05 CPU-h (three small Python scripts in `scripts/`), 1 process. `finds/` is empty:
no program shorter than the store was found.

## 0. Verdict

**Nothing I can name clears 50 private instructions a day on two Kaggle accounts, with one conditional exception
that is already in flight (the mitmwalk kill test, due ~14:45 UTC today). No untried structural idea survives
counting plus the exact checks already recorded.**

- The gold zone's 3.3-6.8% on random-like 151+ programs is a small, smooth step in search quality, not a different
  kind of program. In a zero-overhead tree model (section 2) our records behave as if each instruction chose among
  83-102 pool values; gold needs 94-116, the visible #1 109-136. The counting cap is still 23-30% above us. So there
  is room, no threshold, and nothing that looks like a trick.
- Every "other field" method on the brief's list is either the same thing as an engine we have (stochastic
  superoptimisation = the annealers, exhaustive superoptimisation = the exact meet-in-the-middle rebuild), or is
  subsumed by an exact check that returned 0 (e-graphs, LLL / PSLQ relations, factor-based rebuilds), or is ruled out
  by arithmetic at this size (Pippenger / Yao multi-target chains, whole-program SAT / ILP).
- New data checks close the remaining "hidden structure" holes: random-like targets are uniform d-digit numbers,
  nothing is shared between puzzles, loose value limits are already used by the walkers (section 3).
- What does fit the gold zone's numbers is hardware: 10 to 30 GPUs or 300 to 750 cores per team running the
  walk-plus-deep-rebuild engine class (section 4). Our two accounts are 0.36 of one T4 and about 60 cores.
- The one thing that can still move the estimate: the walk-oracle test now running on 2 teammate kernels. Read it
  with the table in section 5: 4 or more strict finds puts a CPU scale-out at about 50 a day gross on paper; 2-3 is
  a silver tool; 0-1 closes the line. The current stop rule (0-1) is right; the bar for "gold-relevant" is 4+.

## 1. Hypotheses for the gold zone's 6-13 per random-like puzzle

| # | Hypothesis | Mechanism | Status after this round |
|---|---|---|---|
| G1 | Public-class walk at 10-30 times our cores | Round 13 law: marginal yield 85 x C^-0.76 per CPU-h. At a team's own cumulative 1e5-3e5 CPU-h that is 0.0135-0.0058 per CPU-h, so 105 a day over the public needs 7,800-18,000 CPU-h a day = 325-750 cores. The public as a whole (~1,000 CPU-h a day at ~70k cumulative) should make ~18 a day by the same law; it makes 13-43. | Fits in size. Does not fit in shape: constant compute gives a concave lead (t^0.24), the leads grew linearly for 12 days. Needs a compute ramp, or G2 / G3. |
| G2 | Walk + exact deep rebuild (depth 5-7) on 10-30 GPUs | Measured public rates 0.2-0.5 per GPU-h (pulir 0.21, goodpjw 9-16 a day on one machine). 105-240 a day = 9-50 GPUs all day. A walk keeps making fresh pool values, so the rate need not decay, which matches the linear leads. Started 12-13 Dec, the day lightningv08 published the CUDA "conditional leaf" search. "GPU pipeline" is the only description of a faster team's tool. | Best fit. This is rounds 14 and 19's engine; our quota is 8.6 T4-h a day. |
| G3 | A private walker 10-100 times better per core | Heuristic-contest specialists (wata, Rauru, kanra824) with own incremental evaluators and better move selection. | Cannot be tested from outside. Our rewrites gave 1.5x (round 12). |
| G4 | Agent-evolved engines at lab scale | Tufa Labs, Cong Lu and others; = G1 + G3. | Same as G1 / G3 for us. |
| G5 | A structural trick in the puzzles | Planted programs, related targets, limit or register loopholes. | Ruled out, section 3. |
| G6 | A different program architecture | Product tables, digit schemes, additive bases. | Ruled out by arithmetic, section 2. |
| G7 | Joint multi-target moves | One new hub for 2+ values. | Ruled out one-shot by rounds 13 and 19 (hub scan, JLN, all-solutions join: 0), and by counting (multi, section 4). |

## 2. First principles: why there is no trick, and what "5% better" means

Random-like targets are uniform random numbers (section 3). For a uniform target only one operand of its last
instruction can be a value that already exists; the other is forced. Repeating that, a target's private part is a
tree of k instructions over k + 1 pool leaves, and it exists only by coincidence, so k + 1 leaves must supply all
b bits of the target: (k + 1) x log2(n_eff) = b. This is the "one lookup per instruction" law of round 12 with the
closure bonus made explicit. If every instruction were private to one target (no overhead at all), L = T x k.

Fit on today's store (`scripts/neff.py`, 329 random-like 151+ records):

| band | puzzles | mean L | bits per instruction | counting cap (log2 L + 2.44) | we are at | n_eff | n_eff / L | n_eff needed for gold (-3.3%) / #5 (-5.8%) / #1 (-6.8%) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 151-175 | 128 | 163 | 7.56 | 9.78 | 77% | 83 | 51% | 94 / 105 / 109 |
| 176-200 | 92 | 192 | 7.70 | 10.02 | 77% | 102 | 53% | 116 / 130 / 136 |
| 201-230 | 63 | 213 | 7.36 | 10.17 | 72% | 86 | 41% | 98 / 109 / 114 |
| 231+ | 46 | 246 | 7.27 | 10.38 | 70% | 88 | 36% | 101 / 113 / 118 |

- Reading: a record uses about half of its own values as effective choices per leaf (a third at 231+, the register
  wall). Gold means 13% more effective choices, #1 about 33% more. That is a continuous quantity that any better
  search raises a little; there is no step in it. The leaders are still 17-25% under the counting cap.
- Architectures (G6). Any scheme that fixes a table first pays for the table: Yao / Pippenger digit schemes need
  T x b / k additions for window k plus a 2^k table; reaching 160 at T = 30, b = 40 needs k >= 7.5 and a table of
  180, total over 340. Their B / log B optimality is asymptotic and useless at B = 1,200-1,800 bits. Signed
  subset sums of m big products need m = 26 for 40 bits and about 13 additions per target unless partial sums are
  shared, and sharing partial sums between uniform targets is again a coincidence at 1 / n per lookup. Division adds
  at most 1 bit per instruction and needs N = T x d under the limit (0.6-2.7% of instructions today).
- Coincidence methods (LLL / PSLQ, factoring T - s, simultaneous approximation for a common multiplier). A relation
  with unit coefficients over at most 6-7 leaves is exactly what the meet-in-the-middle rebuild enumerates (round 19
  mitm: 1,080 exact depth 4-5 queries on records and plateau variants, 0 gains; public: 0 of 26,898 targets at up to
  2 new values, 2.06 million windows to depth 5). Relations with more terms or larger coefficients cost more
  instructions than they save. A shared multiplier x with small T_i mod x for k targets saves at most 20 bits over
  all 2^20 choices of x and costs 2-3 instructions (15-22 bits): break-even, which is why the frontier sits on the
  law.
- e-graphs / equality saturation. Algebraic rewrites of one cone are a subset of the exact rebuild; rewrites across
  values with up to 2 new values each are JLN (round 19 multi, 0 in 483 neighbourhoods; its alternatives were
  "almost all re-associations", i.e. exactly the e-class members, and nearly all cost +1).
- Whole-program SAT / ILP, column generation. CP-SAT's bound on a whole program was 77 against 193 after 120 s
  (multi). With a relaxation that weak the duals do not point at useful new values; pricing would be blind
  generation, which is what the walk does. Prior under 3%; not tested.
- Learned value functions / beam: killed in round 12 (learn, proxy) on the same question.

## 3. Data checks run here (`scripts/gen.py`, `scripts/neff.py`, `scripts/look.py`)

Kill tests stated first: (a) any pair of 151+ puzzles sharing targets, or (b) target digit lengths or positions that
are not uniform, or (c) the validator accepting something the engines do not use, would each be a lead. Positive
control for (b): round 3's structured families fail the same uniformity tests.

- Across all 1,000 puzzles: 26,902 targets, 26,858 distinct; the 23 repeated ones are all below 241,285 and none is
  in a 151+ puzzle. 36 starting-value sets repeat, all tiny ones such as (7, 31). No transfer between puzzles.
- 203 of the 329 random-like 151+ puzzles have all targets of one digit length d. In those, the position of 6,114
  targets inside [10^(d-1), 10^d) has mean 0.493 and variance 0.0830 (uniform: 0.5 and 0.0833). The other 126 are
  the mixed and shared families with a random half (round 3). Leading digits over all of them: 1,509 ones against
  942 nines, which is the structured half, not the uniform half. So: uniform d-digit numbers, no planted program
  (agrees with rounds 9 and 12, by a different test).
- value_limit is either just above the largest target (151 puzzles, limit = 0.95-1.0 x 10^d) or 1.2-3.4 x 10^d
  (178 puzzles). Records on loose-limit puzzles do use values above the largest target (7 of 14 in a sample of 25),
  so the walkers already use the room; round 12 found no length difference between tight and loose limits.
- `src/validate.py`: a target only has to appear once (it need not be held), targets equal to starting values are
  free, results must be in [1, limit], subtraction must stay positive. All engines already rely on exactly this.
  No loophole.
- One record read in full (scored_0010, 166 instructions, 31 targets of 40 bits): 40 instructions of small layer,
  then a dense web of + and - between 30-40-bit values in which targets feed other targets. Nothing in it is a
  regular scheme; it is what an annealer leaves behind.

## 4. What the gold zone's rate costs in hardware, and what we have

| engine class | measured rate | hardware for 105 a day (gold line's growth) | for 175 a day | ours |
|---|---|---|---|---|
| CPU walk on the public frontier (round 13 law) | 0.0058-0.0135 per CPU-h at 1e5-3e5 CPU-h own cumulative; ours now 0.005-0.017 on random-like | 325-750 cores all day | 540-1,250 cores | ~60 cores (10 kernels x 4 vCPU x ~22 h = 880 CPU-h a day, plus ~540 CPU-h from 2 TPU sessions when the queue allows) |
| GPU walk + deep rebuild | 0.1 (our gpud2) to 0.5 per GPU-h | 9-44 GPUs all day | 15-73 GPUs | 8.6 T4-h a day = 0.36 GPU |

- Lead needed on 28 Jan by the law: 354 x (C^0.24 - 70,000^0.24) = 4,200 to 6,000 gives C = 0.84 to 1.75 million
  CPU-h, i.e. 1,060-2,200 cores for 33 days. We can deliver about 46,000 CPU-h by then (round 13: 90-230 lasting
  instructions at 0.002-0.005 lasting per CPU-h).
- So on the stated hardware the gap is a factor of 20 to 40 in compute for any engine class with a measured rate.
  A 50 times better engine is what G3 would be; we have not found one in 19 rounds and I have no candidate.
- Outside my brief but the only non-merger lever I can see, for the user to decide: rented compute. 15-30 cloud
  T4-class GPUs or ~1,000 spot cores for 33 days is a budget of a few thousand dollars at usual spot prices (my
  rough figure, not a quote), and it only pays if section 5's test passes first.
- Also for a human, 15 minutes: read the competition forum in a browser for topics opened after 13 Dec by gold-zone
  names (round 19 leaders could list only 20 of 160 topics through the API). A published hint is worth more than any
  agent round.

## 5. Ranking by expected private instructions a day on our hardware

| rank | candidate | expected a day | evidence | kill test | cost to build |
|---:|---|---|---|---|---|
| 1 | Walk + exact depth-5 oracle on all CPU kernels and TPU (mitmwalk scaled out) | 3-8 (moves); up to ~16 x f gross, see below | moves' anatomy (133 clean cases, depth 5-7); mitm 0 of 96 variants (rate under 3%) | in flight: 2 kernels, ~4,200 variants, ~86 CPU-h | 2-3 agent-days for an incremental C++ version |
| 2 | GPU deep oracle in the walk (gpudeep) on 60 T4-h a week | 1-3 | gpudeep projection 0.1-0.3 per T4-h; gpud2 0.1 | already set: 0 merged in the first 11 h walk -> park | built |
| 3 | slowcool on fresh public records (as now) | ~2 | 0.055-0.065 per CPU-h on fresh records only | running | none |
| 4 | LP-dual guided column generation over a wide value universe | under 1 (prior under 3% that it works at all) | weak relaxation (77 vs 193) | from a pre-release record, 2+ of the public's instructions on 2 of multi's 5 puzzles | 2 agent-days; not recommended |
| - | everything in sections 2 and 3 | 0 | counting, exact checks | - | - |

Conversion for the mitmwalk harvest (f = strict finds verified by `common.check` over both kernels):

| f in ~4,200 variants (~86 CPU-h) | rate per CPU-h | all our CPU (~1,400 CPU-h a day when both TPU sessions run, ~880 without) | meaning |
|---:|---:|---:|---|
| 0-1 | under 0.012 | under 16 | stop the line (the standing rule) |
| 2-3 | 0.023-0.035 | 20-50 gross | silver tool; build the incremental version, 200+ first |
| 4-7 | 0.05-0.08 | 40-115 gross | first engine of ours that reaches the bar on paper; scale out at once and re-measure |
| 8+ | 0.09+ | 80+ gross | also the case for asking the user about rented compute |

Gross means before decay (the nearest plateau of each record is finite: 109 puzzles of 201+, 220 of 151-200) and
before the public re-finds the same instructions (round 13: 23-30% of gross was kept as lead).

## 6. Recommended round 20 briefs

Plainly: **no brief clears the 50-a-day bar today.** Two are worth launching, the first only on a result.

1. **walkscale** (launch only if the mitmwalk harvest shows f >= 2). Goal: a production walk-oracle engine: exact
   depth 5 run incrementally after each batch of accepted plateau steps (only chains that contain a new value),
   depth 4 on cuts of 5, a find restarts the walk from the new record, puzzles ordered by measured hit rate, 200+
   first; depth 6 as a one-shot on the TPU host for fresh records. Kill test: on moves' controls 95% found inside
   stated depth; then under 0.03 verified finds per CPU-h over the first 400 CPU-h -> stop. Deliverables: engine dir
   under `kaggle/engines/`, a fleet profile, an end-to-end runner test, the measured rate by band.
2. **rateaudit** (cheap, launch with the harvest). Goal: decide G1 against G2 / G3 with data we have: (a) fit the
   round 13 law and a constant-rate model to boruikang's hourly lines for ranks 5, 10, 25, 50, 100 from 13 Dec and
   say which is rejected; (b) from the mitmwalk rows, the hit rate per variant against distance from the record and
   against cut size, which gives the rate an incremental engine would have per CPU-h and per T4-h; (c) one page for
   the user: hardware needed for 125-175 a day under each surviving model. Kill test: none (analysis); deliverable
   is the page. Under 1 CPU-h, at most 2 API calls.
3. None. I do not recommend a third. Column generation (rank 4) is the only untried method left on the list and its
   prior is too low to spend a round on while rank 1 is undecided.

## 7. What I did not do

- No new engine and no search runs: every search-type measurement I could afford in 2 CPU-h is a smaller copy of
  one already recorded (mitm's 96 variants) or in flight (4,200 variants).
- G1's "compute ramp" and G3 are not tested; section 4's hardware figures rest on public rates measured by others.
- The n_eff model is a fit, not a bound; it ignores magnitude classes and the register limit.
- Cloud prices are my rough figures, not quotes.

## Kaggle request

None.
