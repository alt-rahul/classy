# Round 12 think - first-principles notes (7 Dec)

Scripts here: anat.py (class table), anat2.py (one program listed), anat3.py (L vs targets), resid.py (cohort
residuals), gen.py (uniformity tests), hist1.py (public fall by class), trend.py (structure over time), limit.py
(headroom vs registers), remat.py (price of a register), e1/ (register relaxation run).

## 1. Where the score is (store 125,057)
- rand 79.7k (independent 44.5k, mixed 24.4k, shared 10.8k), pure 42.3k, small 2.9k.
- Independent, >= 28 targets: ops per target 5.40 / 6.86 / 8.18 at 40 / 50 / 60 bits = 7.17-7.19 bits per op,
  flat in the target size. It depends on the number of targets only: 13.5 targets 6.17, 29.5 targets 7.18,
  33 targets 7.3 bits per op, i.e. bits/op ~ log2(5 T). Law: L ~ T b / log2(5 T).
- Counting bound for an unordered DAG of L values with free operands: L (log2 L + 2.44) >= bits, i.e. 9.75 bits
  per op at L = 160: the frontier is at 74% of it (40-bit), 70% (60-bit). The gap is exactly "the second operand
  carries no information" (chain law: each op looks up ONE pool value).
- Cohort residual of L against (T, bits, starts) on independent puzzles: sd 2.08 ops (1.13%). Slack to the cohort's
  10th percentile 668, to the 25th 394. The top teams' ~2% lead is beyond the cohort minimum: they shifted all puzzles.
- Independent targets are uniform random (6,450 targets: divisibility by 2..32 as expected, residues mod starts flat,
  pairwise gcds as expected). No planted program.

## 2. Structure and its trend (trend.py, independent, per puzzle)
| | L | mid values | big additive | big shared | fan-1 |
| 40-bit 25 Nov -> now | 165.3 -> 161.1 | 73.4 -> 62.1 | 18.6 -> 29.5 | 10.8 -> 17.6 | 58 -> 54 |
| 50-bit | 210.5 -> 205.3 | 108.5 -> 101.5 | 11.6 -> 17.3 | 5.4 -> 7.7 | 86 -> 82 |
| 60-bit | 251.1 -> 244.0 | 124.1 -> 118.5 | 11.0 -> 15.0 | 5.3 -> 6.3 | 114 -> 110 |
Shorter programs = fewer mid-layer (product operand) values, more big values made by + - from other big values and
used 2+ times. 40-bit programs are far along this path, 50/60-bit ones are not (6-8 big shared values against 17.6),
and that is not the value limit (limit.py: same numbers for limit/maxT 1.0 and 3-4) but goes with the register peak
(43.5 at 40 bits, 47.3-48 at 50/60 bits).
- Public fall after the Su-YongAn release (30 Nov -> 7 Dec): independent 40-bit 0.45%, 50-bit 0.07%, 60-bit 0.13%;
  mixed 0.55 / 0.39 / 0.16. Su-YongAn's own release: 1.55 / 1.73 / 2.09%. The public walk is 3-6x weaker on
  register-bound puzzles (53k ops) than on 40-bit ones; Su-YongAn's pipeline was not.

## 3. Price of a register (remat.py)
Greedy recomputation in the stored order (no rescheduling): 40/50-bit programs free ~1 register per extra
instruction; 60-bit ~2-3 instructions per register. Known value of the 49th register: 1 instruction (0774, 0470), 0450
needs 2 registers for 1. So rematerialisation is break-even at best. Killed (agrees with round 9 transfer 3.6).

## 4. The public stall is by program size, and it is an allocation artifact (regpub.py, size.py)
Public gain 30 Nov -> 7 Dec (after the Su-YongAn release) on random-like puzzles, by register peak and length of the
30 Nov program: L < 180: 0.38-0.46% whatever the peak (44 or 48); L 180-219: 0.06-0.12% whatever the peak;
L >= 220: 0.13%. Size, not the peak, separates them.
| length bucket | puzzles | instructions | share | goodpjw runs (7 d) | wins per 1,000 runs | public gain per week | Su-YongAn release |
| < 60 | 136 | 3,504 | 2.8% | 2.2% | 0 | 0.00% | 0.06% |
| 60-99 | 183 | 15,990 | 12.8% | 7.6% | 0.78 | 0.03% | 0.15% |
| 100-149 | 331 | 38,501 | 30.7% | 73.2% | 0.86 | 0.21% | 0.38% |
| 150-199 | 217 | 37,497 | 29.9% | 14.7% | 1.42 | 0.34% | 1.38% |
| 200+ | 133 | 29,809 | 23.8% | 2.3% | 1.29 (1 event) | 0.11% | 1.87% |
(goodpjw `anneal_by_size.csv`, Apache 2.0, scout9 copy.) The main public grinder gives 2.3% of its runs to the programs
that hold 23.8% of the score; its per-run win rate there is not lower. Su-YongAn's lead was largest there. The
triwalk author says the walk is not register-aware on 200+ programs and runs them little.
Consequence: (a) gains on 200+ random-like programs are caught by the public ~3x more slowly than on 150-199;
(b) our fleet's `skip_classes: rand` removes exactly these.

## 5. Compute arithmetic (why the lead is what it is)
- Su-YongAn: 85 threads x ~14 days = ~28.6k CPU-h -> lead 1,263; yield ~C^-0.76, so cumulative gain ~ C^0.24.
  With r(28.6k) = 0.035 per CPU-h: gain(C) = 354 (C^0.24 - C0^0.24). A further 2,500 needs C ~ 2e5 CPU-h
  (170 cores for 7 weeks, or "3,000 credits" of spot CPU). The public (~1,000 CPU-h/day) is on the same curve.
- A lead of 2,000 on 28 Jan against a public that has spent ~70k CPU-h by then needs ~280k CPU-h on this curve.
  We have ~36k (TPU 4.5k/week + local). A 2x engine is worth a factor 2^0.24 = 1.18 in gain. Only a change of the
  curve itself (not speed) or independent sources can close the gap.
- Lineage arithmetic: an equal-length, distinct lineage wins 4.2% on its first 60 s run = 2.5 wins per CPU-h, against
  ~0.03 for the converged frontier program. The scarce input is distinct programs at excess 0, not CPU.

## 6. Su-YongAn's own notes (Apache 2.0 notebook, scratchpad rl/nb_sy/nb.txt) against these numbers
- "A fresh random target costs log2(t) / log2(0.5 N) - 1 on a mature pool; no recipe class beats that; what is left
  is how well the targets' trees share helpers, a packing problem." Same chain law as section 1.
- "Removing the 48-register fence, then repairing: shorter sets only on a few register-bound puzzles, each needs
  49-53 registers; recomputation costs exactly what it saves; 0 wins." Agrees with remat.py (section 3).
- "The instruction saved is usually a small constant (< 4096): 78% of walk wins." trend.py agrees: 64-73% of the
  fall since 25 Nov on independent puzzles is in the smallest third of values. But small.py: the number of computed
  values < 4096 per independent 40-bit program is 15.8 +- 5.4 (range 5-29) and does not correlate with the length
  residual (r = 0.10; 50/60-bit -0.04 / -0.02). So "fewer small constants" is not a design target by itself.
- Lineage numbers: excess 0 wins 1.14% per run, 4.2% first run; excess >= 2: 0 of 359. GPU walk: 1 GPU = 0.5-2.3
  cores. Knock-out-and-ban of a small constant: 0 vs 0 (2.9 vs 2.2 CPU-h, no power).

## 7. Experiments
- E1 (frontier 60-bit, R=64 vs 48, 240 s): stopped after one run (0 events); replaced by E2/E3.
- E2 (25 Nov program of 0167, 242 vs 233 today, 120 CPU-s): stock 0 events, 103 of 104 register checks failed and
  rolled back; no-rollback arm 0 events. Stopped (no power).
- E3 (20 Nov program of 0167, 251 vs 233 today, 60 CPU-s): stock 0 events, only 12 register checks in 60 s (the walk
  is almost never within 1 of the best); no-rollback 0. Even 7% of known slack gives nothing in 60 s on a 60-bit
  program, where a 105-instruction pure program with 11% slack gives ~6 per minute. Stopped; led to E5.
- E5 (20 Nov programs of 60-bit puzzles, 60 CPU-s, trace of cost): 0167 (251, today 233): stock schedule cost
  251 -> 254 255 253 254 253 253 254 255 253 253 253 (never back within 1 of the start); 4x colder
  (pu0 0.005 -> 1e-4): 255 254 253 255 252 255 253 252 254 253 253; 20x colder: 254 253 253 ... 252 253. 0 events
  in all three. 0612 (256): 263 259 259 258 261 257 257 258. The temperature is not what holds it at +2..+4.
- E6 (frontier programs, fixed up-move probability, 40 CPU-s each, set dumped every 50 accepted moves; J = Jaccard
  to the start set): share of time at excess 0 / +1 / +2 / +3 and more:
  | puzzle | pUp 0.0003 | pUp 0.002 |
  | 0010 (40-bit rand, 170) | 1.2 / 32.7 / 61.0 / 5.1% | 3.8 / 6.4 / 40.0 / 49.8% |
  | 0002 (60-bit rand, 230), no rollback | 2.5 / 11.0 / 77.5 / 9.0% | 1.4 / 13.2 / 44.7 / 40.7% |
  | 0002 with the stock rollback | 5.7 / 20.7 / 66.7 / 6.8% (35 rollbacks) | 8.9 / 18.1 / 45.2 / 27.8% (48 rollbacks) |
  | 0895 (pure, 106) | 1.0 / 13.7 / 70.3 / 15.0% | 0.1 / 6.1 / 41.1 / 52.7% |
  J stays at 0.70-0.78 for the whole run on the random-like puzzles (0.63-0.68 on the pure one), the states at
  excess 0 have J 0.76-0.81 (pure 0.93): the walk is a stationary cloud around the frontier program, as the lineage
  agent saw. It returns to excess 0 at other sets 2-41 times per 40 s, with 0 wins. Implied density-of-states ratio
  per level near the bottom (0010, pUp 3e-4): (61.0/32.7)/3e-4 = 6e3 from +1 to +2, (32.7/1.2)/3e-4 = 9e4 from 0 to +1.
  So one instruction lower is 10^4-10^5 times rarer inside the cloud; the counting argument gives 2^9.75 = 860 per
  instruction globally. A win has to come from a different core (Su-YongAn: median 36 values replaced, every target
  touched), i.e. from the hot phase, not from this cloud.
- E7 (0010, frontier, stock schedule 0.02 -> 0.0005 per cycle, each cycle restarts from the best set, 96 CPU-s per
  arm): 2 cycles of 48 s: peak +14, lowest J 0.62, end at +2 (J 0.68); 8 x 12 s: peak +13.9, J 0.65, end +2.1;
  24 x 4 s: peak +10.6, end +1.5, 17 cycles back at excess 0; 60 x 1.6 s: peak +9.3, 50 cycles back at excess 0.
  No cycle of any length had a state with J < 0.65 at excess <= +1 in its last 40%. Even +14 does not leave the cloud.
- core.py (which values the fixed-temperature walk ever drops; E6 dumps at pUp 0.002): 0010: of 139 non-target
  values 96 are present in >= 98% of the states (mean fan-out 2.70), 32 are soft (fan-out 1.03), 11 in between;
  0002: 133 rigid of 202 (fan-out 2.61), 43 soft (1.05); pure 0895: 41 rigid of 77. The walk only re-arranges
  single-use private chain values around a frozen shared layer (69% of the non-target values, 75% of the program
  with the targets).
- E8 (tw_bh.cpp, new: knock out ONE rigid value by directed up-moves that give its users other derivations, ban it,
  cold walk 3 s; 0010 frontier, 20 random rigid victims): 9 could not be removed within 3 s under a +5 cap,
  bottom +1 in 6, +2 in 5, never 0. Removal takes 0.01-1.8 s.
- E9 (tw_bh chain, 0010 frontier, 240 CPU-s, accept a new base if its bottom is within +1 of the best, 3-4 s per
  step): random victims: 14 accepts of 60, all at +1, but the final base still holds 96 of 96 rigid values (only
  soft values were hit). Rigid victims only, 30 bans kept: 1 accept in 80 steps (bottoms from the +1 base: +2 in 22,
  +3 in 9, +4 in 1, not removable in 47). A rigid value costs at least one instruction each time; the cold walk does
  not win it back in 3 s. Single-value knock-out basin hopping is KILLED (rule: < 10% accepts).
- winshared.py (public history, random-like, after the Su-YongAn release, 152 improvement steps): the old program has
  a median of 77 shared values (fan-out >= 2) and 58 private ones; a step replaces a median of 7 shared (15% in
  total) and 27 private (42%). 27.6% of steps replace <= 2 shared values, 40.1% <= 5, 40.8% >= 10. Su-YongAn's
  release programs replace 81% of the shared values (298 puzzles, median gain 4): other lineages.
- No strictly shorter program was found in any check. `found/` is empty. `variants/equal_length_variants.json` holds
  11 validated equal-length programs from the runs (only two differ from the store: 0010 at J 0.75 and 0.81).
- Not run: E4 (does the number of critical users of a small constant fall before a win; code in e4/).
- CPU used: about 50 CPU-minutes of engine runs plus ~5 of Python.

## 8. What the checks say about each candidate source of a 2-3% shorter program
| candidate | check | result |
| other arithmetic forms (division, differences of products, base-k digits, near squares) | chain law over 215 independent puzzles; uniformity tests on 6,450 targets | every form is "one lookup among ~5T same-scale values per instruction"; L = T b / log2(5T) holds within 2% at 40/50/60 bits and 13-33 targets; fixed-radix forms have fewer choices, not more. Dead. |
| better use of registers, recomputation | remat.py, Su-YongAn, 40-bit programs at peak 48 have a smaller remainder (5.9) than those at <= 45 (8.3) | price of a register 1-3 instructions, value <= 1. Dead. |
| leaner small-constant layer | small.py | count 5-29 per program, uncorrelated with length. Not a target. |
| colder or size-scaled schedule for large programs | E5 | no effect on a program with 18 instructions of known slack. Dead at this power. |
| shorter cycles (more samples) | E7 | more returns to excess 0, all in the same cloud (J > 0.65). No new low states. |
| core basin hopping by single knock-outs | E8, E9 | 1 accept in 80. Dead. |
| shared-layer redesign in one step | counting | one instruction lower is 860x rarer globally, 10^4-10^5 inside the cloud. Only search finds it. |
| compute on under-walked programs | size.py, regpub.py | 200+ programs: 23.8% of the score, 2.3% of the main public grinder's runs, public gain 0.11% per week. Open. |
