# Round 9 - transfer of techniques from other contests and from the literature (7 Dec)

Question: can a method from other optimisation contests or from the addition-chain / straight-line-program literature
beat the converged public frontier (store 125,080) by the ~1,450 instructions needed for the top 10?

Short answer: **no construction from the literature comes close, and no single transfer is a 1.4k lever by
back-of-envelope.** The measurements below explain why (the frontier is tight against every single-target and group
floor we can compute, and it sits on a huge plateau), and they isolate one mechanism that the public engine handles badly
and nobody has measured before: **on 60-bit puzzles the walk is almost never in a state that fits 48 registers**.
The two proposals worth building are both about that (section 5). Everything else is listed with its kill argument.

All scripts and logs are in this directory. Experiments ran on one core at nice 15, 75-240 s each.

## 1. Where the frontier stands (store, 7 Dec)

`stats.py`, `regress.py`, `../redteam/retro.py` (per-class history, written by the red-team agent, re-run here).

| class (>= 20 targets) | puzzles | ops | ops/target | bits/op | mean register peak | public drop 27 Nov -> 7 Dec |
|---|---|---|---|---|---|---|
| independent 40-bit | 81 | 13,055 | 5.38 | 7.21 | 43.5 | -2.1% |
| independent 50-bit | 74 | 15,196 | 6.81 | 7.15 | 47.4 | -2.0% |
| independent 60-bit | 60 | 14,641 | 8.17 | 7.18 | 48.0 | -2.4% |
| mixed (random-like half) | 148 | 24,379 | 5.51 | 7.4-8.4 | 42-45 | -2.4% |
| shared, random-like half | 67 | 10,791 | 5.30 | | | -2.2% |
| shared pure | 248 | 26,144 | 3.51 | 8-10 | 35-40 | -0.85% |
| multiplicative pure | 117 | 10,056 | 2.86 | 7.5-12 | 28-36 | -0.5% |
| small (< 20 targets) | 123 | 2,949 | 2.88 | | 11-21 | -0.1% |

- The public frontier still falls ~2% per 10 days on every random-like class (79k ops) and has almost stopped on the pure
  structured ones. The leaders' 2% lead is the same curve further along. Any lever has to act on random-like puzzles.
- The frontier never recomputes a value: 1 duplicate value in 125,080 instructions.
- Bits per instruction are flat at 7.2 for random targets of every size. A chain that adds one operand from a pool of P
  live values carries log2(P) + 2 bits per instruction = 7.6 at P = 48. The frontier is at the "one pool operand per
  instruction" rate for a 48-register pool. The counting bound (both operands free, 12-13 bits per instruction, ~100 ops
  for 30 targets of 40 bits) needs a joint design that no search can find (2^1200 programs).

### 1.1 Exclusive cones: the frontier is tight against every floor (`jc.py`, `gc.py`)

Single-cone floor = shortest rebuild of one target from all other values of the program (round 4: 5 / 6 / 7 instructions
at 40 / 50 / 60 bits, measured by exhaustive search).

| independent | exclusive cone per target (mean, max) | pair cone max | disjoint pairs per puzzle at 2 x floor | group excess over floor (all puzzles) |
|---|---|---|---|---|
| 40-bit | 1.78, max 5 | 10 | 0.22 | 0 |
| 50-bit | 2.65, max 6 | 12 | 0.59 | 0 |
| 60-bit | 3.45, max 7 | 14 (9 pairs at 15) | 1.43 | 31 |

- No target anywhere has a cone above the floor, and no pair is above twice the floor. The old "lever B" (group rebuilds
  at the single floor) now has a potential of 31 (independent) + 54 (mixed) instructions in total. Dead.
- Two thirds of the cost per target (5.38 - 1.78 at 40 bits) is in shared hubs and the bootstrap. Any gain has to come
  from restructuring shared values, not from re-deriving targets.

### 1.2 What the walk sees (instrumented copies of the public triwalk: `tw_hs.cpp`, `tw_cap.cpp`, `tw_rev.cpp`)

- **Cones never exceed the floor during the walk either.** Histogram of (cost above best, removable set f, size of x) over
  all rebuild attempts (`ex_*.err`, `cap_scored_0002.err`, cap on f lifted to 12): at cost = best the largest f is
  4 / 5 / 6 at 40 / 50 / 60 bits, i.e. cone = floor at most. An "exact floor rebuild when the walk exposes a cone above
  the floor" would never fire. Killed.
- **The plateau is huge.** 99% of accepted states are new (`rev*.err`: 123,697 of 125,098 at best+2 in 70 s on
  scored_0010; 97-99% at best and best+1). A tabu list / visited-set hashing would change nothing. Killed. It also means
  improvements are needles: the walk visits ~10^5 distinct sets per minute without finding one.
- **Registers do not hide quick gains.** Public triwalk on frontier programs with the register count raised
  (`relax_*.err`): scored_0001 (50-bit) and scored_0010 (40-bit) with 48 / 50 / 52 / 56 / 64 registers, 75 s each, and
  scored_0002 (60-bit) with 48 / 64 / 200 registers, 150 s each: no shorter set in any run. Relaxing registers is not a
  cheap descent.
- **But at 60 bits the walk is almost never schedulable.** triwalk checks every 400 accepted swaps (when cost <= best+1)
  whether the current set still fits 48 registers (1 try, 4,000 annealing steps) and otherwise jumps back to the last
  feasible set. scored_0002: 62 of 63 checks fail (0 of 38 with 64 registers). With the check every 25 swaps and 20,000
  steps (`tw_chk25`, 27 Nov programs of scored_0002 / 0020 / 0031): 145 of 155, 188 of 235, 501 of 512 fail. So even 25
  swaps away from a feasible program the set no longer fits. A heavy scheduler (8 tries x 1M steps, ~4 s) rescues 16 of
  49 failed states (`hv_scored_0002.err`): one third are false alarms of the weak check, two thirds are infeasible or
  very hard. 50-bit (scored_0001): 12 of 24 checks fail. 40-bit: 0-1 fail.
  Consequence: on 60-bit puzzles the engine walks ~4,000 swaps through sets that cannot be emitted, is thrown back, and
  repeats. A strictly shorter set found out there is tested once with 3 x 60,000 steps and dropped if that fails.

## 2. Other contests: which search frameworks won, and what maps onto our problem

No contest found with our exact shape (many numbers, few + - * / instructions). The closest by structure:

| Source | Winning framework | Our analogue | Status here |
|---|---|---|---|
| Santa 2023 (polytope permutation puzzles) | beam search with a learned or hand-made distance heuristic; replacing a path segment between two states by a shorter one found by bidirectional search; huge compute | segment = window of the program between two live sets; "distance" = remaining cost of the targets | window/cone rebuilds are at the floor (1.1); a heuristic that points the walk somewhere is what we lack (see P2) |
| AHC long contests (annealing-heavy) | one fast annealer with incremental evaluation; infeasibility handled by a penalty inside the objective, never by rollback; hand-designed potentials to give plateaus a slope; kicks | triwalk is the fast annealer; feasibility (registers) is checked every 400 swaps with rollback; no potential | P1 (feasibility inside the walk), P2 (potential) |
| Topcoder MM / Hash Code / ICFPC | LNS with an exact sub-solver (ILP, DP) on the destroyed part; local branching | CP-SAT over a universe of candidate values | tried on small universes (SX round 5, lineage unions round 6); P3 is the missing variant |
| Santa 2019-2022, 2024-2025 | massive multi-start plus recombination; "best of many lineages" | lineage unions | exact recombination proved the frontier optimal inside unions (round 6) |
| Hardware synthesis: multiple constant multiplication (Hcub, RAG-n, Kumm's ILP, pipelined adder graphs) | "optimal part" (targets one step away) + "heuristic part" (pick the successor with the best cumulative benefit over all targets); ILP only for adder depth <= 3-4 | Hcub's benefit function = our round-3 hub seeding with lookahead (killed: 121 -> 126); pipelined adder graphs = register-constrained scheduling | nothing new for values of 40-60 bits |
| Compilers / pebbling (Sethi; rematerialisation in Chaitin-Briggs allocators) | recompute a cheap value instead of keeping it in a register | a program may compute a value twice | never used by the frontier; analysed in 3.6: not worth it |

## 3. Literature, with a number for each

Reference point: 30 independent 40-bit targets cost 163 instructions on the frontier (5.38 per target), 53-bit: 6.8-8.2.

1. **Binary / window / Horner digit methods (Brauer, Yao 1976).** Yao's addition sequence bound: log N + c * m * log N /
   log log N = 40 + 30 * 40 / 5.3 = 266+ additions for 30 targets of 40 bits. With multiplication and base 2^10 digits:
   3 Horner steps = 6 instructions plus 4 digits at ~1 each = 10 per target. Both lose by 1.6-1.9x.
2. **Pippenger (1980), vector addition chains, Straus, the transposition principle.** Asymptotic optimum for m numbers of
   n bits with additions only: n + mn / log2(mn) = 40 + 1200 / 10.2 = 157, with a (1 + o(1)) factor that is ~2 at this
   size. Multiplication does not enter these constructions, so the best case equals the frontier and the realistic case
   is 250+. The duality addition sequence <-> vector chain breaks once products of two computed values are allowed.
3. **Bos-Coster.** Repeatedly replaces the largest target by its difference to the next. For uniform random targets the
   differences are again random numbers of the same size (round 3: peel hit rate 0%); the heuristic needs many targets
   per bit to win and we have 30 targets per 40-60 bits. Cost > 250.
4. **Shortest SLPs / integer complexity (tau(n), Markstrom's factorial searches, Gnang-Zeilberger).** Only lower bounds
   and exhaustive tables for tiny n. The counting bound for our sizes is ~100-116 instructions for 30 x 40 bits; random
   targets cannot all be far below it, and no constructive method approaches it.
5. **Lattice (LLL / CVP) representations over a small shared basis.** For random targets the bits of the coefficients add
   up to the bits of the target whatever the basis (one equation, counting). Small coefficients only help because small
   values are cheap, and then t = c1*b1 + c2 with c1, c2 from the pool is exactly the frontier's dominant shape
   (floor 5 at 40 bits = 1 + 1 + 2 + 1). No gain on independent targets. For the shared family the lattice problem is the
   approximate-common-divisor problem and recovers the planted (M, B): the public programs already sit on those
   (round 5), and pure structured classes move 0.5-0.85% per 10 days.
6. **Rematerialisation / pebbling with recomputation.** The frontier never recomputes although 158 of 215 independent
   hard programs peak at 46+ registers. Value of a register: d(ops)/ops = -1 / (R * ln2 * (log2 R + 2)) = -0.4% per
   register at R = 48, i.e. ~0.85 instructions per register on a 216-instruction program, while recomputing one value
   costs 1 instruction and frees the register only over one gap (9.6% of steps are at the peak, 23% within 1 of it, 23
   values live over half the program: `liveprof.py`). Net <= 0. Together with the register-relaxation runs (no gain with
   64 or 200 registers): do not build a rematerialising scheduler.
7. **Meet in the middle.** Single cones are at the MITM floor everywhere (1.1, 1.2). The unexplored shape is a joint
   rebuild of two targets through a new shared intermediate that is not on a floor derivation of either (three-way MITM:
   forward set of depth-d values, backward sets of both targets). Calibrated count: a target of b bits has about
   2^(9.6k - b - 5) k-instruction derivations from the ~200 program values (fits: floor 5 / 6 / 7, 6-14 alternatives at
   the floor for 50 bits). A pair then has about 0.1-0.3 joint solutions at 2 x floor - 1. Pairs that would gain are
   those at exactly 2 x floor: 25 / 81 / 258 pairs in all 40 / 50 / 60-bit independents. Expected gain 20-40
   instructions, 100-200 if generalised to groups and iterated, and half of the 60-bit hits would fail scheduling.
   Not worth an engine by itself.

## 4. Tiny experiments run here (all negative or diagnostic)

| Experiment | Files | Result |
|---|---|---|
| Register relaxation, frontier programs | `relax.sh`, `relax2.sh`, `relax_*.err` | 0 gains with 50-200 registers, 13 runs of 75-150 s |
| Heavy re-schedule of failing states | `tw_hs2.cpp`, `hv_scored_0002.err` | 16 of 49 quick-check failures are schedulable with 8 x 1M steps |
| Check every 25 swaps | `tw_chk25`, `ab_*.err` | 94-98% of checks fail on 60-bit programs; no gain in 100 s in either arm (27 Nov programs, 5-7 instructions above today's frontier) |
| Cone histogram in the walk | `tw_hs.cpp`, `tw_cap.cpp`, `ex_*.err`, `cap_*.err` | cone <= floor always at cost = best |
| Revisit rate | `tw_rev.cpp`, `rev*.err` | 1-3% revisits |
| Redundancy bias (prefer swaps that add more triples than they remove) | `tw_beta.cpp`, `ab2_*.err` | pilot, 95 s per arm (beta 0, +0.7, -0.7) on the 27 Nov programs of scored_0026 (177, now 167) and scored_0754 (167, now 158): no arm improved; uninformative, the bias rejected only 3-10% of swaps |

Lesson for all A/B tests on this problem: 100 s on one core finds nothing even on 10-day-old programs with 7-10
instructions of known slack. An A/B needs at least 30-60 core-minutes per arm and several puzzles; plan P1 / P2 tests so.

## 5. Proposals

### P1. Register-aware walk for register-tight puzzles (feasibility inside the move, not every 400 swaps)

Target: independent 50- and 60-bit (29.8k ops), mixed / shared random-like 60-bit (~20k ops). Peak 47.4-48.0.

Why: section 1.2. The public engine explores sets that cannot be emitted and is thrown back; shorter sets found there
are mostly lost. AHC practice is the opposite: keep the constraint inside every move.

Algorithm (changes to `kaggle/engines/tri/triwalk.cpp`, the scheduler pieces already exist):
0. (5 lines, in `tw_hs.cpp`) when a strictly shorter set fails `schedule(out, 3, 60000)`, hash the set and, if unseen,
   run the heavy schedule (8-60 tries x 1M steps, ~4-30 s). Costs nothing unless the event happens; expected to rescue
   about one third of the lost events. Also log every such event (count, minimal overflow): this is the measurement that
   sizes the rest of P1.
1. Keep a live schedule (order `sc.seq` + one derivation per value) for the current set. On a swap (add w, drop u):
   insert w at the position inside [after its operands, before its first user] with the least overflow, delete u,
   switch the derivations of u's dependents to the ones `tryRemove` found, then run at most ~300 warm `annealOrder`
   steps (300 x O(230) ~ 40 us, the same order as one proposal; applied to ~600-1,800 accepted swaps per second).
2. Acceptance: overflow becomes part of the energy. Swap accepted if overflow(R_eff) <= cap_ov, with cap_ov = 0 at
   cost = best and 1-2 at best+1 / best+2 (up-moves may pass through light infeasibility, like the existing cost cap).
   Undo by the reverse swap (add u back, drop w), not by `loadSet`.
3. R_eff as a parameter: walking at R_eff = 47 or 46 while accepting improvements at 48 makes feasibility robust
   (slack of 1-2 registers) instead of razor-thin. Round 4 measured that 50-bit programs can be packed into 46.
4. Quick variant for a first measurement without step 1: `chkEvery = 1` with the existing `initSchedule` (it is warm
   through `posv`) and `chkIters = 2000`; on failure undo by `loadSet(feasSet)` (slow, ~1 ms, fine for a test).

Estimate: cannot be derived from first principles. Bounds: the classes fall ~2.2% per 10 days in public (~1,000
instructions per 10 days on these 50k ops) with engines that waste most of their time on them; if the feasible walk
multiplies our yield there by 2-5x it is worth roughly 100-300 instructions over the remaining seven weeks at our
compute (one TPU session ~400 CPU-h ~50 merged today). Not the whole gap by itself.

Positive control: 27 Nov programs of scored_0002 / 0020 / 0031 / 0051 / 0058 / 0060 (`old_*.txt` here; 5-13 instructions
above today's frontier): the new engine must reach today's lengths at least as fast as the public engine.
Kill: (a) step 0 logs fewer than 1 lost shorter set per 2 CPU-h on 60-bit puzzles (then nothing is being lost), or
(b) after 6 puzzles x 1 h per arm the feasible walk is not ahead of the public engine on the positive control.

### P2. A potential for the plateau: scheduling slack first, learned features second

Target: all random-like puzzles (79k ops).

Why: 99% of states are new and the plateau has no slope; top AHC and Santa 2023 solutions give plateaus a slope with a
secondary objective. The only quantity we know to matter mechanically is register slack (P1). Candidates beyond that are
unknown, so they should be learned, not guessed (my hand-made guess, redundancy = triples minus values, did nothing in
the pilot).

Algorithm:
1. Slack potential (needs P1 step 1): energy = cost + lambda * overflow(R_eff = 46). Plateau swaps that lower the
   overflow at 46 are always accepted, others with probability exp(-lambda * delta).
2. Learned potential: run the public engine on programs with known slack (27 Nov store, ~2,000 instructions above
   today on random-like puzzles), log at every accepted state a feature vector (cost - best, triples - values, number of
   values with crit = 0, candidate count, f histogram of the last 50 rebuild attempts, overflow at 46 / 48, number of
   values per size bucket) and whether a new best follows within the next N swaps. Fit a logistic model; use its
   log-odds as the secondary objective. One core-day of logging gives ~10^8 states and a few hundred improvement events.

Estimate: unknown until step 2's fit is seen; a potential that doubles the hazard is worth the same order as P1.
Positive control: the fitted model must rank held-out pre-improvement states above random states (AUC > 0.6).
Kill: AUC < 0.55, or no arm ahead after 6 puzzles x 1 h on the 27 Nov programs.

### P3. Exact irreducible exchanges by local branching (only if P1 / P2 leave time)

Target: independent 40-bit (register peak 43.5, so results can be emitted) and the 27k ops of random-like mixed.

Why: triwalk reaches an exchange "add k, drop k+1" only if some drop becomes possible after at most 2 adds (cost cap 2).
Exchanges that need 3-5 simultaneous adds are invisible to it. Round 5's SX searched this universe on structured puzzles
only, with 10-16k candidate values, and timed out on hard puzzles.

Algorithm: universe = current values V plus triwalk's candidate list (values in at least 2 triples with pairs of V,
~1,500, lossless for one-ring exchanges). All triples inside the universe. CP-SAT: x_v, one derivation literal per
(value, triple), integer levels for acyclicity, local-branching constraints sum(dropped) <= 6 and sum(added) <= 5,
objective <= |V| - 1, hint = current program. Then the existing scheduler.
Estimate: unknown, probably tens of instructions (the walk's own plateau is huge, so irreducible exchanges are not
obviously needed). Positive control: kick a frontier program up by 2 with triwalk up-moves; the model must return to the
frontier length. Kill: control fails, or 0 gains on 20 independent 40-bit puzzles at 120 s each.

### Not proposed (killed here, see sections 1, 3)

Digit / window / Pippenger / Bos-Coster constructions; lattice bases; rematerialising scheduler; register-relaxed
descent; exact floor rebuild on cone excess; tabu / state hashing; lever-B group rebuilds (85 left); pair MITM with a
shared new hub (20-40).

## 6. Sources

- Bos, Coster, "Addition chain heuristics", CRYPTO '89 (CWI report CS-R8945): https://ir.cwi.nl/pub/5809/5809D.pdf
- Pippenger, "On the evaluation of powers and monomials", SIAM J. Comput. 9 (1980): https://core.ac.uk/download/70974097.pdf
- Vectorial addition chains (duality with addition sequences): https://en.wikipedia.org/wiki/Vectorial_addition_chain
- Straight-line programs for integers: https://arxiv.org/pdf/1212.2549 , https://arxiv.org/pdf/1306.3091
- Multiple constant multiplication (Hcub; ILP): https://spiral.ece.cmu.edu/mcm/gen.html , https://arxiv.org/abs/2210.02742
- Pebble games and register allocation (Sethi; recomputation): https://perso.ens-lyon.fr/loris.marchal/docs-data-aware/notes-pebble-games-2020.pdf
- Santa 2023 beam search with learned heuristics: https://arxiv.org/pdf/2502.13266

Only ideas were taken from these; no code or data was downloaded. All code here is a patch of the public triwalk
(Apache 2.0 Kaggle notebook, already in `THIRD_PARTY.md`) or our own.
