# Round 15 / density - can a global constructive encoding beat the frontier's density on random-like puzzles?

Date: 17 Dec 2026. Store at the time: 124,325 (random-like 459 puzzles, 79,162 instructions).

## Verdict: KILL

Expected lasting gain by 28 Jan from a "fundamentally different, global, constructive encoding": **0 instructions.**

Reasons, in order of weight:

1. **The premise is wrong.** The 9.08 bits per instruction on "pure" puzzles is planted structure, not a better
   encoding. Measured: a random number of the same size as a pure target needs >= 4.1-4.5 new instructions even when
   the complete frontier program of that pure puzzle is given as a free pool, while the real pure targets cost
   3.3-3.6 instructions all-in. Real pure targets are 20-27% cheaper than random numbers of their size. That is the
   whole 17-20% density gap. There is no "quarter of the gap" for random targets to close.
2. **The frontier already encodes a random target at about the free-pool marginal cost.** Exact measurement
   (exhaustive search over every derivation of up to 5 new instructions): adding one more random 39-bit target to a
   complete 152-value frontier program costs 5 new instructions in 7 of 8 cases, 6+ in 1 of 8, and never 4 or less
   (0 of 60 on two such puzzles). The frontier's all-in cost on that puzzle, including building the whole pool from
   6 start values, is 5.21 per target. So the frontier pays about 2% for its pool. An encoder that derives each target
   generically from a shared pool cannot get under that marginal cost; only a pool co-adapted to the targets can
   (the small frontier programs sit at 0.87-0.92 of it), and co-adaptation is what the walk does.
3. **Every named scheme loses on paper and in the prototype.** Each instruction whose two operands are both forced
   (the multiply and the add of `x*y + r`, every Horner step, every lattice combination `a*h1 + b*h2`) carries no
   information. Shared-base Horner carries at most 3.6 bits per instruction against the frontier's 7.2. A constructive
   prototype with an exact depth-5 oracle and globally chosen hubs lands 8-17% above the frontier on six 19-bit
   puzzles (251 vs 222 instructions) and 29% above on a 28-bit one (49 vs 38). It does not match the frontier on any
   puzzle, and does not even reach the store of 20 Nov on these puzzles (234).
4. **The headroom that theory leaves open is real but only search reaches it.** Counting bounds allow 9-40% below the
   frontier depending on how strict the argument is (section 2). The leaders sit 2-6% below. A fitted free-pool
   marginal-cost model puts the floor for independent puzzles at 0.88 x frontier. The frontier's edge over generic
   insertion comes from co-adaptation of 150-250 values across all targets at once (a shared value serves 10-11
   targets). I found no closed-form or lattice construction that produces that co-adaptation. The only thing that
   does is the walk that rounds 13 and 14 already priced.

What a build-out would have needed to show, and did not: a from-scratch program within 0% of the frontier on at
least one puzzle. Best result: +7.7% on the smallest puzzle (scored_0701, 28 vs 26).

Nothing outside `research/round15/density/` was changed. Nothing was submitted, launched, posted or downloaded.
CPU used: about 1.3 CPU-h.

## 1. Anatomy of the 459 random-like frontier programs

Scripts: `src/anat.py` (output `anat.json`), `src/slots.py` (`slots.json`), `src/shape.py`. Set level: one value per
instruction, a value is "shared" if it lies in the cone of 2 or more targets, "private" if in the cone of exactly one.
Earlier anatomy (round 7 anat.py on scored_0010, round 12 anatomy of steps, round 13) was reused and is not repeated.

| band | puzzles | n targets | L | target bits | L/n | private per target (incl. the target) | shared per target | fan-out of a shared value (targets) | uses per value |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| independent, L < 150 | 34 | 16.3 | 77.7 | 31.0 | 4.69 | 1.50 | 3.19 | 8.0 | 1.69 |
| independent, 150-199 | 98 | 29.8 | 169.1 | 41.7 | 5.70 | 1.82 | 3.88 | 11.2 | 1.85 |
| independent, 200+ | 110 | 30.3 | 227.1 | 54.7 | 7.50 | 2.98 | 4.52 | 9.8 | 1.88 |
| structured random-like (mixed, shared) | 217 | 30.0 | 161.1 | 42.8 | 5.37 | 2.04 | 3.32 | 11.5 | 1.84 |

- **Shared layer.** 60-68% of all instructions are shared, and a shared value sits under 8-11 targets (a third of the
  puzzle). These programs are one web, not a hub layer plus private chains.
- **Private chains.** Private cone sizes (values, including the target): 150-199 band 1: 27%, 2: 29%, 3: 22%, 4: 16%,
  5: 5%, 6: 1%. 200+ band: mode 3-5, up to 7. 17-26% of targets are operands of other values.
- **Per-target marginal cost.** Removing one target frees only its private cone (1.5-3.0 instructions). Its true
  share of the program is L/n = 4.7-7.5.
- **By value size** (S < 0.3, M 0.3-0.7, B > 0.7 of the mean target bit length), values per target, 150-199 band:
  small shared 0.54, mid shared 1.83, mid private 0.26, big shared 1.25, big private 0.81, target 1.0. 200+ band:
  1.04, 2.58, 0.86, 0.73, 1.24, 1.0. Operator mix: + 34-37%, - 33-36%, * 26-31%, / 2%.
- **Register wall** (true liveness: a register counts while its value is still to be read):

| band | mean live | peak live | mean log2(live) |
|---|---:|---:|---:|
| independent < 100 | 14.0 | 20.6 | 3.62 |
| independent 100-149 | 29.1 | 42.4 | 4.67 |
| independent 150-199 | 32.3 | 46.2 | 4.81 |
| independent 200+ | 37.1 | 47.8 | 5.05 |

  By register occupancy (anat.py, slightly over-counts) 73% of the 150-199 programs and 95% of the 200+ programs
  peak at 47-48. The wall binds from about L = 150.
- **Bits per instruction** (target bits / L): independent 7.33, 7.24, 7.22 for the three bands from 100 up, and
  6.29 below 100. It does not rise with L or with the target size once the wall is near.
- **Bits by layer** (entropy accounting, `slots.py`, `shape.py`). An instruction can carry information in three
  places: the operator, the "shape" (how many of its operands are the first use of a fresh value, which is forced,
  versus a re-used value, which is a free pointer), and the free pointers.

| band | operator entropy | shape entropy | shape mix (0 / 1 / 2 fresh operands) | free pointers per instruction (1 + u/L) | bits per free pointer, shape not credited | bits per free pointer, shape credited |
|---|---:|---:|---|---:|---:|---:|
| independent < 100 | 1.60 | 1.41 | 0.33 / 0.52 / 0.15 | 1.18 | 4.00 | 2.79 |
| independent 100-149 | 1.65 | 1.47 | 0.31 / 0.50 / 0.19 | 1.13 | 5.06 | 3.75 |
| independent 150-199 | 1.67 | 1.44 | 0.30 / 0.52 / 0.17 | 1.13 | 4.93 | 3.65 |
| independent 200+ | 1.68 | 1.48 | 0.31 / 0.50 / 0.20 | 1.11 | 4.99 | 3.66 |

  (u = values never used as an operand, which are targets.) The free pointer realises 4.9-5.1 bits when the shape is
  not credited, against log2(48) = 5.58 for a full register file. No independent puzzle exceeds 5.58 (maximum 5.46
  over 242 puzzles). The same holds in the stores of 7 and 9 Dec (4.86-5.12). The first use of a value is the very next
  instruction in 33-41% of cases (median gap 3.3-3.9 instructions) in the walled bands.

## 2. Bounds and theory

### 2.1 Counting bounds
- **Rigorous.** With 48 registers each instruction picks an operator and an unordered pair of registers:
  log2(2 x 48^2) = 12.17 bits. So L >= n x b / 12.17. Frontier programs sit at 59-60% of that (L_frontier is
  1.66-1.69 x the bound). This is the "12.17-bit cap" quoted in PROGRESS.md. It is loose because it counts every
  ordering of independent instructions as a different program.
- **Structural (not rigorous).** Every non-target value must be used at least once. That first use is forced once a
  lazy ordering is fixed, so of the 2L operand slots only L + u are free pointers, each worth at most log2(48) bits
  at the wall. Cap = L x (H_op + H_shape) + (L + u) x 5.58.
  - With the realised operator and shape entropies (1.67 + 1.45): the frontier is at 77% of the cap. Floor 0.77 x L.
  - Without crediting the shape: the frontier is at 91%. Floor 0.90-0.92 x L, or 39,741 against 44,198 on the 242
    independent puzzles.
  - The honest range for "what counting allows" is therefore 9% to 40% below the frontier. It does not exclude a
    better encoding. It does say where the bits are: one free pointer per instruction, worth at most 5.58 bits.
- **Where the frontier loses against the structural cap.** (a) The register file is not full: mean live 32-37 of 48,
  which costs log2(48/34) = 0.5 bits per pointer, 0.56 bits per instruction, 7.7%. (b) Typing: a pointer cannot
  usefully point at every live value (a 20-bit residual cannot be a 40-bit value), about 0.1-0.9 bits. (c) Exact
  division is almost never valid for a random target, so the operator carries 1.67 bits and not 2.

### 2.2 Cost of reaching a b-bit target from a pool of k values in d steps (measured)
`src/reach.cpp` is an exact oracle: given a pool, a limit and a number, it returns the smallest d <= 5 such that d
new instructions (any tree or chain shape over pool values, set level) produce the number. Shapes covered: d = 1;
(0,1); (0,2), (1,1); (0,3), (1,2); (0,4), (1,3), (2,2), where (i,j) are the sizes of the two operand subtrees. The
one shape not covered is a new value used twice inside the same cone. `src/insert.py` asks it for random surrogate
targets (uniform between the smallest and largest real target) against the complete frontier program as pool.

| puzzle | target bits b | pool k | d <= 3 | d = 4 | d = 5 | d >= 6 | marginal cost of a random target | frontier all-in L/n | all-in / marginal |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| scored_0701 | 19.0 | 33 | 27/60 | 33/60 | - | - | 3.53 | 3.25 | 0.92 |
| scored_0584 | 19.1 | 47 | 38/60 | 22/60 | - | - | 3.37 | 2.93 | 0.87 |
| scored_0773 | 28.5 | 45 | 0/60 | 4/60 | 8/12 | 3/12 | >= 5.2 | 4.75 | <= 0.92 |
| scored_0292 | 28.6 | 53 | 0/60 | 11/60 | 12/12 | 0/12 | 4.8-5.0 | 4.60 | 0.92-0.96 |
| scored_0541 | 29.1 | 55 | 0/60 | 8/60 | not run | | >= 4.87 | 4.90 | <= 1.01 |
| scored_0797 | 39.3 | 71 | 0/60 | 1/60 | 1/8 | 7/8 | >= 5.9 | 6.90 | <= 1.17 |
| scored_0478 | 38.7 | 80 | 0/60 | 1/60 | not run | | >= 4.98 | 6.17 | <= 1.24 |
| scored_0023 | 39.0 | 152 | 0/30 | 0/30 | 7/8 | 1/8 | 5.1 | 5.21 | 1.02 |
| scored_0010 | 38.8 | 168 | 0/30 | 0/30 | not run | | >= 5.0 | 5.35 | <= 1.07 |

(The d = 5 columns come from a second, smaller sample with the depth-5 search switched on.)

- The frontier's all-in cost per target, which pays for every shared value and for the bootstrap from 2-7 start
  values, is between 0.87 and about 1.1 times the cost of adding ONE more random target to the finished program.
- All four fully measured points fit d = (b + 7.2) / (log2 k + 0.45) - 1. Read as counting: a derivation with d new
  instructions has d + 1 free leaves worth log2 k + 0.45 bits each, minus 7.2 bits lost to magnitude typing. Pure
  counting would give log2 k + 3 per chain step and 2 log2 k + 1 for the first. The typing loss is about one whole
  instruction per target.
- Applying the fit to every independent puzzle with k = L + starts (the whole program as a free pool, no register
  wall) gives 38,833 against 44,198: **a free-pool marginal floor of 0.88 x frontier** (0.85 at 200+, 0.90 at
  150-199, 0.94 at 100-149, 1.00 below 100). With the pool cut to 48 values the same fit gives 1.22 x frontier, so
  frontier programs already do 22% better than generic insertion from a 48-value window. Treat both as a 4-point fit,
  not as a bound.
- For comparison, the gold line needs -2.0% on random-like (1,613 of 79,162), #10 -3.0%, #1 -6.0%, if all of their
  lead is there. #1 is roughly at the free-pool marginal cost for the 150-199 band (5.35 x 0.94 = 5.03).

### 2.3 The premise: pure 9.08 against random-like 7.3-7.7
Same oracle, surrogates drawn with the bit length of a randomly chosen real target of the puzzle (pure puzzles have
targets of very different sizes).

| pure puzzle | family | mean target bits | pool k | d = 3 | d = 4 | d >= 5 | marginal cost of a random same-size number | real targets all-in L/n | ratio |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| scored_0717 | shared | 27.0 | 110 | 8/30 | 11/30 | 11/30 | >= 4.10 (4.33 in a depth-5 sample of 12) | 3.28 | 0.76-0.80 |
| scored_0894 | shared | 30.8 | 108 | 1/30 | 14/30 | 15/30 | >= 4.47 (>= 4.58 in a depth-5 sample of 12) | 3.28 | <= 0.73 |
| scored_0824 | mixed | 29.8 | 116 | 7/30 | 6/30 | 17/30 | >= 4.33 | 3.56 | <= 0.82 |

A random number costs 22-37% more than a real pure target on the pure puzzle's own pool. Random-like puzzles of
similar pool size sit at 0.87-1.02. The density gap between the classes (7.3-7.7 against 9.08, a factor 0.80-0.85)
is the planted structure of the pure targets (hidden bases, shared multipliers). It is not a property of the
encoding and cannot be transferred.

## 3. Candidate global schemes

Rule used for every estimate: information enters a derivation only through free pointers into the pool (at most
log2 k bits, 5.58 at the wall) and the operator (about 1.7 bits). An instruction that combines two values that were
both made for it carries the operator only.

| scheme | form | cost per b-bit target | bits per instruction | verdict |
|---|---|---|---|---|
| shared-base Horner, mixed radix | t = ((c1 B + c2) B + c3) ..., digits from the pool | 2 per digit, digit <= log2 k bits | (5.58 + 1.7) / 2 = 3.6 | dead on paper: half the frontier's 7.2 |
| table / window methods (Pippenger, Yao) | subset sums of precomputed tables | tables of 2^c values need 2^c registers, c <= 5 | about 2-3 | dead: the 48-register cap removes the tables. Without the cap Pippenger gives n b / log2(n b), about 10 bits per instruction, which is where the 12-bit intuition comes from |
| two-hub lattice | t = a h1 + b h2 | 3 forced instructions, then a and b are two specific numbers of 3b/4 bits picked from 2^(b/2) solutions | 3 + 2 + 2 = 7 at b = 45 against 5.7 | dead on paper |
| simultaneous Diophantine approximation, common mid M | t_i = s_i (M + e_i) + r_i | 3 forced, plus three specific small numbers of about b/3 bits each. One shared M is worth b_M / n = 0.6-2.3 bits per target | about 5-6.6 at b = 28.5 against 4.75 | dead on paper. For random targets Dirichlet's bound is tight: with n targets the common multipliers have b (n-1)/n bits, so LLL finds nothing a scan does not |
| integer relations among targets (LLL) | sum c_i t_i = small | relations with coefficients +-1 exist (3^30 > 2^45) but have about 20 terms | 19 adds for one target | dead on paper |
| exact division, near-equal large values | t = X / d, t_i - t_j | X <= limit and limit / max target is 1.0-1.5, so d is tiny; closest pair of 30 random targets differs by b - 10 bits | no saving | dead on paper. The frontier already uses the rare exact factorisations (734048145963 = 2883947 x 254529 in scored_0797) |
| generic tree x*y + r with free leaves | t = x y + r, x from the pool, y and r built | 2 forced + cost(y) + cost(r); model 5 at b = 39-45 | 7.5-9 | this is what the frontier does; measured in 2.2 |
| global exact selection over a designed universe (CP-SAT) | choose the smallest closed value set | - | - | prototyped (section 4): 40 vs 26 |
| jointly chosen hubs judged by total program length | hub = 1 instruction, kept if a full rebuild gets shorter | - | - | prototyped (section 4): +8 to +17% |

## 4. Prototypes and measurement

All programs were checked with `common.check`. None beats or matches the frontier on any puzzle.

### 4.1 GSEL - exact global selection over a designed universe (`src/gsel.py`)
Universe = every value on a near-optimal solo derivation tree of each target, then values within 1-3 instructions of
the current solution; all derivations among universe values; CP-SAT picks the smallest closed set (rank variables
for acyclicity), 1 worker.
- scored_0701 from scratch: **40 against 26** (universes of 345 and 2,307 values, up to 246k derivations; the lower
  bound stays at 8-15, so the solver proves nothing).
- Control: seeded with the 27-instruction program of the 20 Nov store (531da57) and asked for 26: not found in 90 s
  (1,206 values, 92k derivations). The frontier's 26 differs from that 27 by 15 new values. **The control failed,
  so GSEL's negative result says nothing about slack**, only that this formulation is too weak. Dropped.

### 4.2 HUBSCAN - sequential exact insertion with globally chosen hubs (`src/hubscan.py`, `src/reach.cpp`)
- plain: repeatedly insert the target with the smallest exact cost (oracle, up to 5 new instructions; if nothing is
  within 5, add one bridge value that brings a target within 4).
- orders: the same with randomised tie-breaks, best of N.
- hubs: before inserting, greedily add hub values (each 1 instruction from the pool); each candidate is judged by a
  full rollout, i.e. by the total program length it leads to. This is the exhaustive-scan form of "choose a small set
  of hub values that makes many targets cheap at once"; at this size the scan covers anything a lattice method
  could propose.

| puzzle | targets x bits | plain | best of 300 orders | hubs (8 steps, 120 candidates) | frontier | store of 20 Nov (531da57) | best vs frontier |
|---|---|---:|---:|---:|---:|---:|---:|
| scored_0701 | 8 x 19 | 31 | 28 | 28 | 26 | 27 | +7.7% |
| scored_0635 | 10 x 19 | 39 | 36 | 36 | 32 | 34 | +12.5% |
| scored_0914 | 11 x 20 | 44 | 41 | 40 | 35 | 38 | +14.3% |
| scored_0584 | 14 x 19 | 53 | 47 | 47 | 41 | 42 | +14.6% |
| scored_0121 | 15 x 20 | 54 | 49 | 49 | 42 | 46 | +16.7% |
| scored_0005 | 16 x 19 | 56 | 53 | 51 | 46 | 47 | +10.9% |
| sum of the six | | 277 | 254 | 251 | 222 | 234 | +13.1% |
| scored_0773 | 8 x 28.5 | 51 | 51 (6 orders) | 49 (1 step, 16 candidates, 15 CPU-min) | 38 | 42 | +28.9% |

- CPU: 8-82 s per 19-bit puzzle; 10-60 s per rollout on the 28-bit one.
- The gap grows with target size (+13% at 19 bits, +29% at 28.5 bits), as section 2.2 predicts: with a small early
  pool the marginal cost is far above the frontier's all-in cost.
- Global hub choice is worth 0-2 instructions over random orders (251 against 254 on the six 19-bit puzzles, 49
  against 51 on scored_0773, where one hub step cost 15 CPU-minutes and the run was stopped after it; the 49 was
  re-built and checked with `src/hub_one.py`).

### 4.3 Positive controls
- Oracle: on every leave-one-out query in section 2.2 (drop a real target's private cone, ask for the target back)
  the oracle returned exactly the known cone size whenever that was <= 4, on 12 puzzles, 165 of 165 queries. It finds
  the derivations that exist.
- Hub criterion: on scored_0701 the first hub the rollout criterion picks out of 77 candidates is 660 = 238 + 422,
  which is the first instruction of the frontier program.
- What failed as a control, stated plainly: (a) HUBSCAN does not reach the 20 Nov store on any of the seven puzzles
  (251 against 234 on the six 19-bit ones, 49 against 42 on scored_0773), so its distance to the frontier measures the prototype and is not a proof about constructive
  methods. (b) A leave-one-out exact rebuild (`src/loo.py`, strictly shorter cone, up to 4 new values) finds 0 wins
  in 187 cones of the 20 Nov programs of 27 small independent puzzles, although those programs hold 137
  instructions of known slack, and 0 in 150 cones of the current ones. It cannot see slack that is known to be
  there, so "no shorter private cone" is not evidence of optimality (the round 5 SX lesson again).
- The conclusions therefore rest on the measurements of section 2.2 and 2.3, which need no search to succeed, and
  on the paper costs of section 3. The prototypes only confirm the direction.

### 4.4 Extrapolation to the 459 random-like puzzles
- Constructive encoding from scratch: +13% at 19 bits, +29% at 28 bits here; +3 to +16% for the earlier, far heavier
  constructor plus 35 minutes of polish (round 7). 362 of the 459 puzzles have mean target sizes of 38 bits or more, where a
  single rollout needs depth-5 to depth-7 exact searches from pools of 100-250 values (about 10^11 probes each at
  depth 5 and k = 150, measured here: about 2 minutes per query). Expected gain: 0. Expected result if built: several
  percent above the frontier on every puzzle.
- Upper limit of what any encoder could gain, for scale only: free-pool marginal floor -12% on independent puzzles
  (about -5,400 of 44,198); structural counting -9% to -23%. The leaders hold -2% to -6% and got there by walking.
- The 27 independent puzzles under 100 instructions (1,607 instructions) are the only place where exhaustive
  methods are cheap. The fitted floor there is 1.00 x frontier, and the public has not moved them since late
  November. Nothing to gain.

## 5. What a build-out would have been, and the kill test it failed

Sketch (not recommended): HUBSCAN with (1) a depth-6 oracle (sorted two-instruction table, meet in the middle),
(2) register-aware insertion order, (3) hub candidates at depth 2, (4) the walk as polish.
Kill test, set before the batch: match the frontier from scratch on at least 1 of 6 small puzzles, or come within
3% in sum. Result: 0 of 6, +13.1% in sum. Killed. Items (1)-(4) turn the constructor into the cons5-7 line that
round 6 and 7 already took to +3-16%.

## 6. What I would not conclude
- That the frontier is optimal. Counting leaves 9-40%, the leaders are 2-6% below, and the fitted marginal floor is
  12% below. The slack exists. It is not reachable by a construction that I could name or build.
- The d formula is a fit to 4 points on 4 puzzles; the "0.88" floor inherits that. The measured table is exact.
- The structural cap is an accounting identity plus the observation that no puzzle exceeds log2(48) per free
  pointer. It is not a proof.
- Random surrogates were drawn uniformly between the smallest and largest target, so they are on average slightly
  larger than the real targets (under half a bit for independent puzzles).

## 7. Sources and licenses
No downloads, no Kaggle API calls. Inputs: `data/puzzles.csv` (competition data), `store/best.json` (our merged
store; the programs printed or measured here carry the tags pub:ishankarnick (Apache 2.0), pub:viktorbarbarich
(CC0), pub:prvsiyan), the store snapshots under `research/round14/frontier/data/`, and `kaggle/families.csv`.
Nothing from the excluded sources. OR-tools (Apache 2.0) for CP-SAT.

## 8. Files
- `NOTES.md` - this file.
- `src/lib.py` - loading, class, value extraction. `src/anat.py`, `src/slots.py`, `src/shape.py` - section 1 and 2.1
  (`anat.json`, `slots.json`, `slots_old.json`).
- `src/reach.cpp` (binary `reach3`; `reach`, `reach2` are earlier builds) - exact oracle, d <= 5.
- `src/insert.py` - section 2.2 and 2.3: `insert.jsonl` (d <= 4, 60 or 30 surrogates), `insert5.jsonl` (d <= 5),
  `insert_pure_matched.jsonl`, `insert_pure_matched5.jsonl`. `insert_pure.jsonl` is an early run with unmatched
  surrogate sizes; ignore it.
- `src/loo.py` - leave-one-out control of 4.3.
- `src/gsel.py` - GSEL (`out_0701_scr.log`, `out_0701_ctl.log`).
- `src/hubscan.py`, `src/hub_one.py` - HUBSCAN (`hubscan_19.log`, `hubscan_28.log`); valid programs, all longer than the frontier, in
  `found/` (for inspection only, do not merge).
