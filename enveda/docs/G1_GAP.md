# G1: where can +0.014 on the private set physically come from? (2026-12-08, gold hunt wave)

Scope: analysis only. No push, no submission, no kernel, no Kaggle call. Scripts (scratchpad, not in the repo):
`/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/g1/an.py` (bank rank tables) and
`/tmp/claude-0/-home-user-classy/8ffcbfb4-3034-512a-ab59-ab77701f7727/scratchpad/g1/mc.py` (test-level accounting).
Tags: [M] measured today from files on disk, [B] board read or public probe, [A] assumption, [I] inference.

Units: public about 124-133 molecules, so one molecule from missing to rank 1 = about +0.0078 and rank 2 to rank 1 =
+0.0039. Private about 270: missing to rank 1 = +0.0037, rank 2 to rank 1 = +0.00185. **+0.014 on private = 3.8
molecule-units = 4 rescued truths at rank 1, or 7.6 net rank-2-to-1 promotions with zero broken leaders.**

## 0. Answer first

- The 0.469 we lose splits about **0.37 coverage / 0.03 rank 2 / 0.07 ranks 3-25** (section 3). Coverage is
  about 80% of the loss and sits almost entirely in the weak group, where every recall lever we or the public tried
  read 0.000 on the board.
- The only pools a ranking method can reach hold, on private, about **+0.029 at rank 2** (16 molecules: 8 non-weak,
  3 weak, 5 library lists) and about **+0.03 to +0.05 at ranks 3-25** if rank 1 is opened. Gold needs half of the
  whole rank-2 pool with no losses, or a third of the top-5 pool net. Our gates capture about 1 in 7 today (arm a:
  one public molecule; arm b, cap 20, cap 30, guard 0.70: zero).
- No path has P(+0.014 on private) above about 0.03. All three paths together, with their overlap: about 0.04. This
  agrees with FABLE_PLAN_1208 (P(gold) under 0.03) from an independent accounting.
- One thing that is new: **the "weak lists hold the answer at rank 1 or not at all" probe does not exclude a rank-2
  pool**, and the bank's in-list rank shares predict exactly the 1.5 to 2.5 public weak rank-2 truths that probes #8
  / #9 saw (section 2.2). The pool is real but small: +0.006 private if all were promoted.
- Second new point: lists with a **false library hit** (library_max >= 0.825, truth is another structure) are the
  densest rank-2 pocket we can measure: truth at rank 2 in 39% of them on bank-np against 9-14% elsewhere [M]. No
  arm acts there (every swap has a library guard). It is path 1b below, and it is untested, not killed.

## 1. Evidence used, and what each source can and cannot say

| source | what it gives | limit |
|---|---|---|
| 16 board reads (SUBMISSIONS.md) | total 0.531; signed effect of each arm at a resolution of 0.001 (an eighth of a public molecule) | one number per arm; no per-group read; public only |
| Committed outputs `dist/kaggle/output/*/submission.csv` [M] | how many of the 12 smoke lists an arm touches: swap 0, swap-b 0, fix 1, NLC 4 (0 rank 1), W4-a 12 (0 rank 1), DreaMS arms 12 (3 rank 1), rrf-nw2 12 (7 rank 1) | the 12 molecules are enveda-180 train rows (truth is in train), so they carry no rank information about the test; 388 rows are filler. The four src0 finals are fast commits: **400 placeholder rows, 0 real lists**, so no list diff of a final against its parent exists before the scoring rerun. Fire counts of swap-b, NLC and src0 on the hidden set cannot be read from any file |
| Public stratum probes (KAGGLE_INTEL 11.3) [B] | weak group holds 0.127 of 0.500; reversing weak lists costs 0.121; library-only submission 0.151; VT tier-only lists 0.000 weak / 0.024 non-weak | third-party, one read each, taken at the 0.500 stage; group sizes unknown |
| Our probes #8, #9, #10 [B] | displacement at weak rank 2 costs 0.003; VA inserts hit 0 times | public only |
| bank-np (222 np-examples, NP, <= 600 Da) [M] | rank shares by group, polarity, mass, NP score | base is leak-inflated (MRR 0.854, truth in list 221 of 222): upstream scorers and the NP table know the np-examples. Coverage is not measurable on it. In-list rank shares are an optimistic bound |
| bank v1 (400 out-of-train enveda-180, drug-like) [M] | honest coverage and rank shares for drug-like class 2 | wrong chemistry (NP score median -1.46; 1 molecule with NP score >= 1); three board misses as a gain gate. In-list rank shares are a pessimistic bound for NP |

## 2. Measured tables

### 2.1 Rank of the truth in the fork + swap lists, by group [M]

Group = `lib` (library_max >= 0.825; on both banks the truth's own library rows are masked or absent, so every
`lib` list here is a FALSE library hit), `weak` (kernel flag), `nonweak` (the rest). Columns are shares of the
group's molecules. Metric keys from `casmi.metric.mkeys`; totals reproduce the docs (0.854 and 0.605).

bank-np, 222 molecules (leak-inflated):

| split | n | MRR | rank 1 | rank 2 | 3-5 | 6-25 | missing |
|---|---|---|---|---|---|---|---|
| all | 222 | 0.854 | 0.761 | 0.144 | 0.063 | 0.027 | 0.005 |
| lib (false hit) | 23 | 0.660 | 0.435 | **0.391** | 0.087 | 0.087 | 0.000 |
| nonweak | 101 | 0.871 | 0.782 | 0.139 | 0.059 | 0.020 | 0.000 |
| weak | 98 | 0.883 | 0.816 | 0.092 | 0.061 | 0.020 | 0.010 |
| positive only | 107 | 0.864 | 0.785 | 0.112 | 0.065 | 0.028 | 0.009 |
| both polarities | 96 | 0.869 | 0.781 | 0.146 | 0.052 | 0.021 | 0.000 |
| negative only | 19 | 0.728 | 0.526 | **0.316** | 0.105 | 0.053 | 0.000 |
| mass <= 250 | 46 | 0.891 | 0.804 | 0.152 | 0.022 | 0.022 | 0.000 |
| 250-350 | 76 | 0.807 | 0.697 | 0.171 | 0.079 | 0.039 | 0.013 |
| 350-450 | 67 | 0.888 | 0.806 | 0.119 | 0.075 | 0.000 | 0.000 |
| 450-600 | 33 | 0.843 | 0.758 | 0.121 | 0.061 | 0.061 | 0.000 |
| NP score >= 1 | 137 | 0.826 | 0.715 | 0.168 | 0.080 | 0.036 | 0.000 |
| NP score 0 to 1 | 50 | 0.894 | 0.820 | 0.140 | 0.020 | 0.000 | 0.020 |
| NP score < 0 | 35 | 0.907 | 0.857 | 0.057 | 0.057 | 0.029 | 0.000 |
| honest 95 (GLACIER-ft folds 0, 1) | 95 | 0.866 | 0.779 | 0.126 | 0.074 | 0.021 | 0.000 |

bank v1, 400 molecules (drug-like, out of train):

| split | n | MRR | rank 1 | rank 2 | 3-5 | 6-25 | missing |
|---|---|---|---|---|---|---|---|
| all | 400 | 0.605 | 0.520 | 0.095 | 0.102 | 0.075 | 0.208 |
| lib (false hit) | 53 | 0.283 | 0.208 | 0.075 | 0.094 | 0.094 | **0.528** |
| nonweak | 79 | 0.625 | 0.544 | 0.051 | 0.190 | 0.076 | 0.139 |
| weak | 268 | 0.662 | 0.575 | 0.112 | 0.078 | 0.071 | 0.164 |
| positive only | 313 | 0.608 | 0.521 | 0.109 | 0.080 | 0.077 | 0.214 |
| both polarities | 66 | 0.676 | 0.606 | 0.045 | 0.167 | 0.061 | 0.121 |
| negative only | 21 | 0.334 | 0.238 | 0.048 | 0.238 | 0.095 | **0.381** |
| truth in PubChem, not in the NP table | 378 | - | 0.540 | - | - | - | 0.183 |
| truth in no table | 13 | 0.000 | 0.000 | - | - | - | 1.000 |

Readings [M]:
- **False library hits**: 10% of NP molecules (23 of 222) and 13% of drug-like ones (53 of 400) get a library
  match >= 0.825 to a different structure. The leader is then right 44% of the time when the truth is listed (both
  banks), against 63-83% in the other groups. On bank-np the truth is at rank 2 in 39% of these lists.
- **Negative-only lists**: rank 1 0.53 (NP) and 0.24 (drug-like) against 0.78 and 0.52-0.61 for lists with a
  positive spectrum. Truth at rank 2 in 32% on bank-np (6 of 19). This is the pool arm a already works in.
- **NP vs drug-like**: on the same leaky bank, NP score >= 1 costs 0.08 MRR against the rest, all of it rank
  errors (rank 2: 17% vs 6-14%). On drug-like out-of-train molecules the loss is coverage first: 18% of truths
  that ARE in PubChem never reach a list (the PubChem channel keeps 25 fixed slots).
- **Mass**: no band stands out inside 133-600 Da (n 33 to 76 per band). Molecules over 600 Da are 11% of the
  np-examples (28 of 250), were excluded from bank-np, and are unmeasured everywhere.

In-list conditional shares (rank 1 / 2 / 3-5 / 6-25 given the truth is listed), used in section 3 [M]:

| group | bank v1 (pessimistic) | bank-np honest 95 (optimistic) |
|---|---|---|
| weak | 0.69 / 0.13 / 0.09 / 0.09 | 0.85 / 0.03 / 0.10 / 0.03 |
| nonweak | 0.63 / 0.06 / 0.22 / 0.09 | 0.80 / 0.13 / 0.08 / 0.00 |
| lib (false hit) | 0.44 / 0.16 / 0.20 / 0.20 | 0.53 / 0.40 / 0.00 / 0.07 |

### 2.2 What the weak probes really say [B + I]

- The stratum probe: weak lists hold 0.127; reversed, they lose 0.121 (ratio 0.953, 0.945-0.960 with rounding).
  A reversed list of 25 loses 96% of a rank-1 truth, 92% of a rank-2 truth and 87% of a rank-3 truth. So the ratio
  proves "ranks 1-3 or missing", not "rank 1 or missing".
- #9 (methane at rank 2 of the weak lists #8 changes) read -0.003 = 0.25 to 0.5 public units. Shifting a rank-2
  truth to rank 3 costs 1/6 unit: **1.5 to 3 public truths sit at weak rank 2** (fewer if some loss is deeper).
  omerfarukmerey's fill of ranks 2-9 (-0.003 to -0.004) says the same: about one rank-2 truth pushed to rank 10.
- Bank check: the weak group holds 0.127 x 124 = 15.7 units. With the bank in-list shares that is 18 to 21 listed
  truths, of which 0.5 to 2.7 at rank 2 and 2 to 3.5 deeper. The bank predicts what the probes saw [I].
- So in the weak group about 19 public truths are listed and the other 30 to 50 are missing.

### 2.3 Board reads as molecule counts [B]

| read | units (public) | meaning for the decomposition |
|---|---|---|
| #12 swap arm a +0.004 | +0.5 = one net rank-2-to-1 | at least one rank-2 truth sat in ICE-blind (negative-only, Na / K) lists; caps 20 and 30 add nothing |
| #14 swap-b 0.000 | 0 | the 6-of-6 gate fired on no public truth, or +1 / -1 |
| #13 fix 0.000; public guard 0.70 = 0.531 | 0 | no public molecule hangs on the dual-sync sign or on library hits between 0.70 and 0.825 |
| #11 W4-a -0.004 | -0.5 | the fork's own scorers, list-wide, lose one promotion net on non-weak lists |
| #15 / #16 DreaMS -0.022 / -0.018 | -2.8 / -2.3 | with a weak outside scorer, right leaders broken outnumber truths promoted by at least 2 to 1: right leaders are the majority of listed truths, as on the banks |
| #8, #9 -0.003; #10 0.000 | -0.4; 0 | section 2.2; VA inserts hit no public weak truth (h = 0) |
| #6 -0.002 | -0.25 | own PubChem ranker top 1 at weak rank 2: no hit either |
| VT tier-only lists: 0.000 weak, 0.024 non-weak | 0; 3 | one-edit generation reaches about 3 public non-weak truths and no weak one |

## 3. Test-level accounting of the 0.469 loss

Method: three groups with board-measured contributions; in-list rank shares drawn uniformly between the two bank
columns of section 2.1; the missing share is what is left. 200,000 draws (`mc.py`); cells are median (10%-90%).

Inputs: total 0.531 [B]; weak contribution 0.122-0.132 [B]; true library hits (class 1) 0.145-0.160 at MRR
0.90-0.95, hence 16-17% of molecules [B + A]; weak share of molecules 0.40-0.55 [A: np-examples are 50% positive
only; FABLE_LEVERS 2.1]; non-weak non-class-1 = the rest (0.30-0.42), holding 0.531 - 0.127 - 0.151 = 0.25.

| loss source (share of all molecules x RR lost) | loss | share of the 0.469 | status |
|---|---|---|---|
| weak, truth missing (class 3, plus class 2 never retrieved) | 0.32 (0.26-0.38) | 69% | inferred from [B] + [A] |
| non-weak, truth missing (class 3 on dual / negative lists) | 0.05 (0.00-0.11) | 10% | inferred; widest interval |
| non-weak, truth at rank 2 | 0.014 (0.011-0.017) | 3% | bank shares [M] scaled to the board [B] |
| non-weak, truth at ranks 3-5 | 0.033 (0.019-0.049) | 7% | same |
| non-weak, truth at ranks 6-25 | 0.012 (0.002-0.024) | 3% | same |
| weak, truth at rank 2 | 0.006 (0.003-0.010) | 1% | same; agrees with probe #9 |
| weak, truth at ranks 3-25 | 0.019 (0.014-0.022) | 4% | same; NOT confirmed by a probe |
| true library lists, truth not first (wrong isomer leads) | 0.012 (0.008-0.016) | 3% | [B] total; the rank split 70 / 30 is assumed |
| total | 0.469 | 100% | [B] |

By the user's three classes: **coverage 0.37 (79%), rank 2 about 0.03 (6%), ranks 3-25 about 0.07 (15%).**

Molecules at rank 2 (share of all molecules, then private count at 270): non-weak 2.9% = 8; weak 1.2% = 3; true
library lists 1.7% = 5 [A]. Total 16 private molecules = **+0.029 if every one were promoted and nothing broken.**

Cross-cuts (the same loss cut another way; not additive with the table) [I unless marked]:

| cut | share of molecules | MRR there | loss | note |
|---|---|---|---|---|
| positive only, no library hit (= weak) | 0.45 | 0.28 | 0.32 | coverage |
| negative only | about 0.12 (np-examples 12.4% [M]) | 0.35-0.55 [A] | 0.05-0.08 | no forward model covers it; rank-2 pool about 1.5-2% of molecules = up to +0.009 private |
| both polarities, no true library hit | about 0.25 | 0.70-0.80 | 0.05-0.08 | class-2 isomer errors and class-3 misses |
| false library hit (inside the two rows above and the weak complement) | 0.08-0.10 of molecules [M rate x A share] | 0.3-0.65 [M] | 0.03-0.06 | class-2 part (about 4% of molecules) has the truth at rank 2 in 16-40% of lists: up to +0.004 to +0.008 private |
| class 1 / class 2 / class 3 at 16 / 44 / 38 | - | 0.93 / about 0.80 / about 0.05 | 0.01 / 0.09 / 0.36 | class 2 at 0.80 leaves 0.09 in total for every ranking method |
| over 600 Da | about 0.11 | unknown | unknown | unmeasured; likely glycosides, coverage first |
| NP-like vs drug-like | - | - | - | NP: rank errors (+0.08 MRR gap on bank-np); drug-like: coverage (18% of PubChem truths unlisted on bank v1) |

Assumptions that move the table most:
1. The weak share (0.40-0.55). Each 0.05 moves 0.05 of loss between "weak missing" and "non-weak missing".
2. Public = private in mix. The community guess is more class 3 in private: that moves loss from the rank pools
   to coverage and makes every ranking path smaller.
3. The bank brackets. If test in-list shares are worse than bank v1 (possible for NP isomers under scorers that
   never saw them), the rank pools are larger than shown and coverage smaller. DreaMS's 2-to-1 loss ratio argues
   against a much larger pool.

## 4. Per source: share of the gap, ceiling by 12-13, method family

"Pool" = private gain if the source were fully recovered. "Needed" = capture rate for +0.014 from this source
alone. "By 12-13" = my hard ceiling for what could be built, committed and read by then (first GPU after the 12-12
00:00 reset, one or two board reads, src-free only).

| # | loss source | pool (private) | needed for +0.014 | measured capture so far | ceiling by 12-13 | method family | portfolio status |
|---|---|---|---|---|---|---|---|
| 1 | weak, truth missing | +0.32 | 4% of the missing at rank 1 (4 of about 86) | 0 hits in 6 reads (#6, #8, #10; VT, de novo, DreaMS-analog public) ; DreaMS rescue 0.3-0.8%, ISDB < 1.1% offline | +0.004 | recall: generators, PubChem-wide forward scoring, second candidate sources | all KILLED |
| 2 | non-weak, truth missing | +0.05 | 28% | VT realises about half of 0.024 (1.5 public units); VA-NW about +0.002 | +0.003 | one-edit completion at ranks 2-3 on dual / negative lists | KILLED as an arm (free rider) |
| 3 | non-weak rank 2 (incl. negative-only and false-hit lists) | +0.014 | 100% net | arm a: +1 public molecule of about 4; arm b, caps: 0 | +0.004 to +0.006 | gated rank-1 swap; a scorer the gate can trust | arm a / b in finals; rest open |
| 4 | non-weak ranks 3-5 and 6-25 | +0.045 with rank 1 open; +0.016 with rank 1 locked (promotion to rank 2 only) | 31% net open; 88% locked | NLC +0.003 public on the 0.524 code; GL-ft drop-in +0.001; six-scorer mean-z +0.002; every open-rank-1 vote negative (-0.004 to -0.071) | +0.003 locked; open: no honest scorer exists | locked physics reorder; fold-honest forward model + RRF (leader recipe) | NLC, drop-in = riders; RRF family KILLED |
| 5 | weak rank 2 | +0.006 | impossible alone | none (STRAT switches scorers off there; arm b reaches weak lists: +5 / -0 on bank v1, 0 on the board) | +0.002 | 6-of-6 swap on weak lists | arm b |
| 6 | weak ranks 3-25 | +0.019 open; +0.007 locked | impossible alone | NLC (weak, ranks 2-25): bank-np +0.0011, 37 lists moved | +0.002 | NLC, WTR | rider; WTR parked (bank v1 evidence only) |
| 7 | true library lists, wrong leader | +0.012 | impossible alone | none; nobody has a true vs false hit separator (19 false examples, 0 true ones offline) | +0.002 | hit verification; ExtLib threshold | TAU dose closed; gate untested |

Share of the gap to 0.545 that each source could cover at its 12-13 ceiling: source 3 about 30-40%, source 4 about
20%, sources 1, 2, 5, 6, 7 about 15-30% each at best, and the ceilings are not additive in practice (3, 5 and 7 share
one gate family; 4 and 6 share NLC). Sum of ceilings if everything worked at once: about +0.02. Sum of expectations:
+0.002 to +0.004, the same number FABLE_PLAN_1208 reached from the lever side.

Why the leaders can be at 0.561-0.578 with the same pools [I]: "Need luck." moves the leader on 41% of class-2
questions with fold-honest forward models and still gains; that is source 3 + 4 captured at roughly 50%, about
+0.03, plus a class-3 insert at rank 3. The pool sizes above are consistent with that and with nothing larger. The
tool that does it is a scorer that is honest on NP timsTOF lists. We do not have one: DreaMS-GINE in-list top 1 is
0.10 on bank-np, GLACIER-ft equals stock on NP, PosNeg is at chance on NP negative, and the only NP bank we can
validate on is leak-inflated for every scorer of the fork.

## 5. Gold paths (at most 3), ranked

P = P(this path alone gives >= +0.014 on private by 12-13). Honest numbers; none is good.

| rank | loss attacked | ceiling (pool, private) | method family | what would have to be true | P(+0.014) |
|---|---|---|---|---|---|
| 1 | rank-2 truths outside the weak-missing mass: sources 3 + 5 + 7 (16 private molecules) | +0.029 | **one gate family, three pockets**: (a) arm a on ICE-blind lists (in), (b) 6-of-6 arm b on the rest (in final 1), (c) NEW and untested: a swap on false-library-hit lists, i.e. lift the 0.825 guard only where the library hit and the rank-2 candidate are same-formula isomers and all scorers that have coverage prefer rank 2 | 8 net promotions of 16 with no broken leader; our gates have shown 1 net public promotion in 4 reads. Pocket (c) needs a true-hit control we do not have offline (unmasked np-examples replay, FABLE_PLAN 2.3, not done); on the test true hits outnumber false ones about 2 to 1, so an unguarded version loses | **0.02** (P(>= +0.004) about 0.20) |
| 2 | non-weak ranks 2-5 with rank 1 open: sources 3 + 4 | +0.06 | fold-honest structure scorer on NP timsTOF + RRF with margin lock (the leader recipe) | a scorer with honest in-list top 1 above the fork's on NP lists, built, validated and committed in 4 days. Board says three times that ours are not that (-0.004, -0.022, -0.018) and bank-np cannot validate the fork-side scorers. Re-proposing it needs new evidence that we do not have | **0.01** (expected value negative with today's scorers) |
| 3 | weak-group coverage: source 1 | +0.32 | recall for class 3 / unlisted class 2: generation or wide forward scoring, inserted at rank 1-2 | 4 of about 86 missing private truths placed at rank 1 (or 8 at rank 2). Six board reads and two offline measurements say the hit rate of everything we can build is under 1%; rank-2 inserts also cost about 0.003 public in displaced tails | **0.01** |

All three with overlap: about 0.04. Gold by building is not a realistic plan; the numbers support FABLE_PLAN_1208's
reframing (beat the 0.531 pack by any margin).

What can still shift the odds without a new method [A, not measured]:
- The public gold line is partly selection on noise. 185 teams sit above the pack after thousands of public reads
  on about 130 molecules (winner's curse was +0.019 for the best of 7 equal variants, KAGGLE_INTEL 6); 11 teams
  moved +0.001 to +0.004 overnight with no recipe. If the true level of the rank-24 team is 0.006 lower than its
  public read, private gold sits about +0.008 above the pack output, not +0.014: 2.2 private units, 4 to 5 net
  rank-2 promotions. That would roughly double path 1's P to 0.04-0.05. It cannot be checked before the end.
- The pack (about 900 identical outputs) cannot enter gold as a block, so gold always needs a real margin over it.

## 6. What I would do with this (for main; nothing here is a new killed-lever proposal)

1. Keep both finals as planned. Path 1 pockets (a) and (b) are already in them.
2. The only new, cheap, untested item is pocket (c). Measure before building: on the 23 + 53 false-hit lists of
   the two banks, the library-hit candidate vs the rank-2 candidate (same formula? scorer unanimity? library cosine
   band), and get the true-hit side from an unmasked CPU replay of the library stage on the np-examples. Build an
   arm only if a rule fires on at least 25% of false hits and under 3% of true hits. Value if it works: +0.002 to
   +0.006 private, on lists no other rider touches (disjoint from arm b and NLC). It is a pack-beating rider, not gold.
3. Do not reopen paths 2 or 3 without new evidence; this accounting gives none.

## 7. Not verified

- The weak share of the hidden test (0.40-0.55) and the public = private mix: assumptions.
- The rank split inside true library lists (70 / 30): assumed.
- bank-np in-list shares are optimistic (leak) and bank v1 ones are for the wrong chemistry; the truth is taken to
  lie between them. No honest NP list exists offline.
- Probe numbers quoted from KAGGLE_INTEL (0.127, 0.121, 0.151, 0.024) are single third-party reads at the 0.500
  stage, carried over to 0.531 unchanged.
- Fire counts of swap-b, NLC and src0 on the hidden set: unknown; the committed finals hold placeholders only.
- The private gold line relative to the pack (section 5, last block): a guess.
