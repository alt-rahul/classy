# Round 14 - frontier forensics (13 Dec 2026)

Verdict first: **NO VIABLE PATH TO GOLD.** The 12-13 Dec "new frontier" is not a new method arriving on one day. It
is 4.6 days of normal public progress (98 instructions per day, the same speed as 7-9 Dec) that we merged in one step
after our pause. The gains come from a handful of people who run **exact deep rebuilds of one target's private chain
(6-7 instructions deep) with a GPU meet-in-the-middle**, inside or next to a value-set walk, on the random-like
puzzles. Neither open CPU engine (triwalk, value-set LNS) recovers any of it in a local bench. The gold line tracks the
public frontier at a constant offset of about 1,180 instructions; closing that needs about 12 days of the whole public
community's output held privately, and the best engine we could add (a GPU depth-2 oracle walk on our Kaggle T4 quota)
is worth roughly 25-60 gross instructions per week, with a lasting lead well below that. The only thing worth doing
with it is defending silver. Details and evidence below.

Everything here was written under `research/round14/frontier/`. Nothing outside it was changed, nothing was submitted,
launched or posted.

## 1. Forensics: store 43c95b1 (124,930) vs current (124,480)

Script: `scripts/forensics.py` (output reproduced here), `scripts/pairs.py`, `scripts/history.py`.

- 252 puzzles improved, total 450. Every improved program carries the tag `pub:viktorbarbarich/best_programs.csv`
  (the CC0 aggregator, v182). That file is a merge of everybody's work, so the tag says nothing about who found what.
- Step sizes: 129 x 1, 74 x 2, 33 x 3, 10 x 4, 3 x 5, 2 x 6, 1 x 7 (largest: scored_0979 162 -> 155).
- Elapsed time between the two stores: 9 Dec 04:18 to 13 Dec 18:17 = 4.6 days, so **98 per day**. The store history
  gives 92 per day for 7-9 Dec and 206 per day for 28 Nov - 7 Dec (which includes Su-YongAn's 1,200 release). There
  is no jump in speed.

By class (kaggle/queues.py `pclass`):

| class | puzzles | ops now | improved | gain | gain % |
|---|---:|---:|---:|---:|---:|
| rand | 459 | 79,291 | 244 | 442 | 0.55 |
| pure | 418 | 42,240 | 8 | 8 | 0.02 |
| small | 123 | 2,949 | 0 | 0 | 0 |

By family: independent 197 (125 puzzles), mixed 166 (82), shared 87 (45), multiplicative 0, tiny 0.

By program length before the merge:

| length | puzzles | improved | gain | gain % |
|---|---:|---:|---:|---:|
| <= 100 | 338 | 7 | 7 | 0.03 |
| 101-150 | 322 | 45 | 71 | 0.19 |
| 151-200 | 217 | 116 | 238 | 0.63 |
| 201-300 | 123 | 84 | 134 | 0.48 |

By value limit: all but 3 instructions are on puzzles with a 13 to 18 digit limit; the 13-, 16- and 18-digit groups
(the random-like blocks) take 389 of 450. Puzzles with fewer than 20 targets gained 5.

So: 98% of the gain is on random-like puzzles, 83% on programs of 150+ instructions, 0 on anything small or
multiplicative. Our fleet has kept random-like mostly out of its compute since round 11.

### What the shorter programs look like (`scripts/pairs.py`)
- Median value-set Jaccard between old and new program: 0.58. Median 47 values removed and 46 added per improved
  puzzle. 240 of 252 pairs have more than 20 new values. By step: delta 1 -> 39 removed / 38 added, delta 3 -> 60 / 57.
  This is the deep-annealing signature seen in round 11: a walk across equal-length programs, with one value dropping
  out somewhere. It is not a neat local rewrite in most cases (and 4.6 days can hide several steps per puzzle).
- The 12 pairs with a small diff show the actual move. Two examples (old chain removed, new chain added):
  - scored_0808, 232 -> 231: target 794142731269994044 was `16 * (15809855174 + 65535 * 26261701207) + big`, a private
    chain of 7 instructions. New: `T = (271055386050560 + 51401 + big2) + ((361304416876 * 1227 + 12396562) * 1227)`,
    6 new instructions. A 60-bit target is split into a sum of two halves; one half is a Horner chain
    `(a * c + b) * c` over values the program already has, the other is an existing large value plus small offsets.
  - scored_0698, 203 -> 202: an 8-instruction private chain of one target is replaced by 7 instructions of the form
    `T = 95264 * (x - 226 * y) + ((z - 52) + big + (u + v))`, again a product chain plus a corrected existing value,
    and three kept values change recipe to free the old helpers.
- Tricks seen: split of a target into two values that are each 2-3 instructions from the existing set ((2,2) and
  (3,3) splits), Horner chains `((s op c) op b) op a`, re-using an existing large value as the anchor of a sum,
  recipe changes of kept values so that a helper is no longer needed, and re-ordering to fit 48 registers (several
  public finds only became valid after a scheduling step). Operator mix is unchanged (division stays at 1.9%).

## 2. Methods behind the gains

Read (text and code, nothing run except the LNS engine in section 3):

| who | notebook | what it does | reported yield |
|---|---|---|---|
| goodpjw2008 | santa-2026-deep-rebuild-annealing-lb-124-486 | triwalk walk on CPU + **GPU deep rebuild**: a large value X is re-derived as X = d1 op d2 with d1, d2 each at most 2 instructions from the set ((2,2) split, up to 4 new values), and since 8 Dec as a Horner chain X = ((s op c) op b) op a (3 new values). GPU proposes through a Bloom filter, CPU checks exactly. Their CUDA code is NOT public (dataset has the 25 Nov CPU triwalk only). | 254 of their 271 own savings since 5 Dec came from this move. Per day: 13, 45, 34, 38, 42, 23, 20, 24, 11 (falling). Per run of 150 s: 1.73% on best programs of 150-179, 1.17% on 100-149, 0.18% on 180-219, 0.2% on 220+; 256 savings in 25,358 runs = 0.24 per run-hour. Their CPU annealing in the same days: 17. Horner chains added 15% more shortening rewrites; two other shapes did not pay. |
| nagendraadisesha (Nagi) | santa-2026-gpu-d2-lateral-rebuild-lb-125-190 | the origin of the idea, and the only **public CUDA engine**: thread-safe triwalk header + `gpu_d2_triwalk.cu`, 512 MB 4-hash Bloom filter over all depth-2 values, 4 OpenMP islands query a T4 every ~280 ms (20-35 ms per call), accepts strict and equal-cost rewrites. Self-contained, compiles with nvcc on a Kaggle T4. | -6 live in 8.5 min from 125,212 on 11 chosen puzzles, -17 offline on 3 puzzles (5 Dec frontier) |
| xinzex | santa-2026-cross-cone-cascade-lb-125-061 | Horner-3 cascades T = r0 +- A*(r1 +- B*C) | already tested by us in round 11 (xcone): killed |
| viktorbarbarich | 100k-is-probably-out-of-reach-trying-to-prove-it + the CC0 dataset | value-set LNS `lns.cpp` v3 (cut a private cone, regrow with <= 3 new values by meet-in-the-middle, plateau walk, restart from the merged file at every new public file) on a 32-vCPU machine; plus an exact sort-based CPU search "can this target be made from the rest in k <= 6 instructions" (0.5-14 s per query) with a shift trick for 7 | "roughly three found instructions per 32-vCPU machine-hour" (0.09 per vCPU-h), "almost all right after a fresh start"; a bit over 30 per day; 7 from the exact chain search |
| lightningv08 | 124-530-santa-2026-cuda-meet-in-the-middle | all 7-instruction private cuts, GPU meet-in-the-middle over trees of up to 6 operations, "conditional leaves" (change one branch so another can reuse a new value), separate 48-register scheduler | 10 instructions on 9 puzzles |
| minoriendou | santa-2026-124-498-by-rebuilding-five-targets | removes the exclusive branches of 3-5 targets at once (22-37 instructions), rebuilds them one after another with an offline GPU search, keeps over-budget candidates and then deletes values on the union | 10 instructions |
| kirilltym | 124-518-find-a-shortcut-from-scratch-on-cpu | equal-length exchanges, then an exact 6-step search for 7-step branches (found on a local GPU, replayed on CPU) | 7 instructions |
| leoprovorov | cut-regrow-value-set-search, engine-race-triwalk-vs-value-set-lns | Viktor's lns.cpp unchanged, run on the freshest public programs; a race harness triwalk vs LNS | no own programs below the public merge in the versions read |
| sefacicek46 | hyperwalk-pollard-rho | triwalk fork with a factor-offset rebuild, joint 2-sink hub rebuild, crossover | merge at 124,486; no own yield number |
| sid0sid | four "cloud" notebooks | generated multi-engine drivers over a private solver dataset | our refresh log: 0 puzzles improved by their outputs |
| zhurunda, lucifer19, jinusun, alexchilton, omralinovtllama and about 20 more | atlas / x-ray / merge notebooks | re-publish the merged frontier, register statistics | no search of their own |

Summary: one move class explains the frontier since 5 Dec - **an exact, GPU-searched rebuild of a single large value
4 to 6 new instructions deep**, either inside the annealing walk (goodpjw, Nagi) or as a scan of every 7-8 instruction
private cut (lightningv08, kirilltym, viktorbarbarich, minoriendou). Of the 98 per day, goodpjw's one machine gives 20-45
(about 25 per day over 9-13 Dec), Viktor's 32 vCPUs of LNS about 30 on the day he reports, individual GPU scans ~10
each (about 40 in total over these days); the remainder is not attributable from public text.
The one-shot scans at depth 6 are now exhausted by several people independently ("chains of seven are mostly as short
as they get"); what still pays is the same search inside a walk, where the value set keeps changing.

This also explains our earlier kills. Round 11 d2 tested Nagi's move with a CPU oracle on 20 Nov / 28 Nov controls
(1.07x) and as a one-shot scan of frontier programs (0 gains); round 12 gpu ported the whole walk to the GPU (a T4 =
one CPU core). Neither tested "CPU walk + exhaustive GPU oracle on frontier programs of 150+ over thousands of runs",
which is where goodpjw's 1% per run comes from. Their production log is new outside evidence that the round 11
control was the wrong regime (on shallow programs 72% of accepted d2 moves needed <= 3 new values, which stock
triwalk already covers).

## 3. Local bench (4 cores, 54 min wall, 3.6 CPU-h)

`scripts/bench.py`; logs in `bench/<arm>/log.jsonl`. 108 puzzles sampled (seed 14) from the 165 puzzles that the
merge improved and whose new length is 100-199 (mean 165). 30 s per puzzle, one process per arm, four arms in
parallel. triwalk = our shipped `kaggle/engines/tri/triwalk.cpp` with the fleet's tw_anneal arguments; LNS = Victor
Barbarich's `lns.cpp` v3, unchanged, `g++ -O2` (about 700 moves per second on these programs).

| arm | start programs | CPU-h | known slack below start | gain |
|---|---|---:|---:|---:|
| triwalk | current store (fresh, changed in the last 4.6 days) | 0.90 | unknown | 0 |
| LNS v3 | current store | 0.90 | unknown | 0 |
| triwalk | old store 43c95b1 (the public later found shorter) | 0.90 | 214 | 0 |
| LNS v3 | old store 43c95b1 | 0.90 | 214 | 0 |

- Lasting gain per CPU-hour, measured: 0 for both engines; 95% Poisson upper bound 3.3 per CPU-h per arm, 1.7 for the
  two current-store arms together. 3.6 CPU-h cannot resolve rates of 0.01-0.1; it can only exclude large ones.
- What it does show: with 214 instructions of proven slack under the old programs, neither CPU engine recovered a
  single one in 0.9 CPU-h. The slack the public found in those 4.6 days is not within cheap reach of the CPU walks; it
  took the GPU-depth rebuilds (or far more walking).
- LNS is not a better engine than triwalk here (0 vs 0, and its repair is a subset of triwalk's rebuild: <= 3 new
  values, no product near-misses). Viktor's 0.09 per vCPU-h is a "found before it was public" number on programs
  seconds to minutes old on his own machine, not a lasting-lead number. No reason to add it to the fleet.
- The GPU oracle engine could not be benched: this container has no GPU. See section 5 for the kill test.
- Note: the LNS engine does not check 48 registers on its unchanged starting program (1 of 3 round-trips of an
  unchanged program came back unschedulable by the simple allocator); only strictly shorter results matter and those
  are checked by the engine and by `common.check` in the driver.

## 4. Gold gap

- Lines: gold 123,309, public frontier 124,486, our store 124,480 (124,474 at 19:20 after the next hourly merge).
- **The gold line moves with the public frontier.** Gap gold-to-public: 1,191 on 8 Dec (123,767 vs 124,958), 1,177
  on 13 Dec (123,309 vs 124,486). Gold fell 458 in 5 days = 92 per day, the public 94 per day. #10 widened from
  ~1,475 to 1,655 and #1 from ~2,490 to 3,986. So gold is not "1,171 and done": it is a standing lead of ~1,180 over
  a frontier that keeps falling ~100 per day, i.e. about 12 days of the whole public community's output, kept private.
- Where the top teams' advantage sits, from evidence:
  - Per-class frontier speed 9-13 Dec (`scripts/history.py`): rand 150-199 0.141% per day (53 per day), rand <150
    0.115% (16), rand 200+ 0.098% (27), pure 0.007% (2.8), small 0. Pure has moved 22 instructions in 6 days.
  - Target bits carried per instruction: pure 9.08, rand <150 7.68, rand 150-199 7.57, rand 200+ 7.29. Random-like
    programs are 17-20% less dense than structured ones. If random-like only closed a quarter of that density gap it
    would be worth ~3,500 instructions; pure and small have nothing comparable.
  - Su-YongAn's 30 Nov release: lead 1,208 on 298 random-like puzzles vs 55 on 47 pure (round 11 / 13).
  - goodpjw: 150-179 pays 10x more per run than 180+, because 88% of 200+ programs sit on the 48-register wall.
  - Proven lower bounds are useless here (29,703 by viktorbarbarich, 33,323 by kiyotomokuroda); Viktor's counting
    guess for the optimum is 110k-120k, and #1 is at 120,500.
  So the 1,180 is almost certainly on the 459 random-like puzzles (1.5% of their 79.3k), most of it at 150-199 and,
  for teams with a register-aware walk, at 200+. It is the same walk as the public's, about 12 days further along,
  bought with GPUs and tens of thousands of CPU-hours.
- Can we get there by 28 Jan (46 days) with a few hundred Kaggle CPU-h per day?
  - Current fleet: 0.011-0.016 per CPU-h x 300 CPU-h = 3-5 gross per day, 150-220 gross by the deadline, lasting lead
    perhaps a third of that (the public re-finds or passes most of a follower's gains).
  - Best case with the GPU oracle engine (section 5): +25-60 gross per week, +160-390 by the deadline, minus heavy
    overlap with goodpjw, who runs the same move 24 h a day and publishes hourly.
  - Sum: a lasting lead of roughly 50-200 by 28 Jan in the best case. Gold needs ~1,180 and that number is not
    shrinking. Short by a factor of 6 or more. **No concrete method reaches gold.**

## 5. Verdict and recommendation

1. **Gold or top 10: no viable path.** Reasons: the gold gap is a standing 12-day lead over the public community,
   the open engines yield 0.01-0.02 per CPU-h at this frontier (0 in 3.6 CPU-h here, even on programs with 214 known
   slack), and the one move that still pays 10-20x more per walker needs GPUs, of which we have about 60 T4-session
   hours per week across two accounts.
2. **Do not add a CPU engine.** LNS v3, hyperwalk and the sid0sid drivers are the same neighbourhood as triwalk or a
   subset of it; the bench and their own notebooks show no lasting yield above triwalk. This would be a
   handful-of-instructions change and falls under the user's pivot rule.
3. **Only candidate that is not a handful: a GPU depth-2 oracle walk on the Kaggle T4 quota** (the fleet's GPU slots
   currently run CPU engines on the GPU hosts).
   - Source: Nagi's notebook (Apache 2.0, built on goodpjw's Apache 2.0 triwalk): `gpjw_engine_ts.hpp` +
     `gpu_d2_triwalk.cu`, embedded in one code cell, compiles with `nvcc -O3`. Read here, not run. It needs the
     Horner-chain shape added (goodpjw: +15%) and our register check (round 12 regcheck) to match what goodpjw runs.
   - Expected, if goodpjw's per-run numbers transfer to a T4 with 4 walkers: 60 session-hours per week x 4 walkers x
     0.12-0.24 per run-hour = 29-58 gross per week on programs of 100-179 instructions, falling as the reservoir
     drains (their daily take halved in 8 days). Lasting lead after public overlap: perhaps 5-20 per week.
   - Kill test before any build-out: one T4 session of 9 h on best programs of 150-179 (their best band). At 1% per
     150 s run and 4 walkers that is ~860 runs, ~9-15 strict gains expected; kill at <= 3.
   - Honest sizing: this is worth it only as silver insurance (the silver line is the public frontier minus about 7;
     our lead is 5), not as a step towards gold. If the user's bar is "meaningful relative to gold", it does not clear
     it and the right call is to stop engine work.
4. Cheap and certain, regardless of the above: the 4.5-day pause cost 450 instructions and ~1,550 ranks, more than
   every engine we have built. Keeping the hourly public merge alive and resubmitting after each merge is worth more
   per hour than any search we can run. The CC0 aggregator `viktorbarbarich/santa-2026-best-programs-explained` is
   re-versioned many times a day and by itself carried the whole 450.

## 6. Sources and licenses

Used as data or read as text. Nothing from tkm2261's ag-santa2026-exp8d datasets, nagiss re-uploads or anything
naming Ebrahimzadeh was used; three pulled notebooks whose text mentioned one of those names (evgendvorkin,
kmmmvs, lucifer19) were deleted unread from `dl/`.

| source | license | use |
|---|---|---|
| dataset viktorbarbarich/santa-2026-best-programs-explained v182 | CC0 (API metadata) | metadata and file list only (the programs were already in the store through src/refresh_public.py) |
| goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-486 | Apache 2.0 (public Kaggle notebook) | text and embedded run statistics (GPU_STORY) |
| nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190 | Apache 2.0 (stated in the notebook) | text; engine identified as candidate, not run |
| viktorbarbarich/100k-is-probably-out-of-reach-trying-to-prove-it | Apache 2.0 | text; `lns.cpp` v3 |
| leoprovorov/cut-regrow-value-set-search-santa-2026, leoprovorov/engine-race-triwalk-vs-value-set-lns | Apache 2.0 | text; the copy of `lns.cpp` v3 that was extracted to `dl/lns_src/lns.cpp`, read in full, compiled and run in the bench |
| lightningv08/124-530-santa-2026-cuda-meet-in-the-middle | Apache 2.0 | text |
| minoriendou/santa-2026-124-498-by-rebuilding-five-targets | Apache 2.0 | text |
| kirilltym/124-518-find-a-shortcut-from-scratch-on-cpu | Apache 2.0 | text |
| sefacicek46/santa-2026-hyperwalk-pollard-rho-lb-124-486 | Apache 2.0 | text |
| sid0sid/santa-2026-div-horner-mitm7-cloud, sid0sid/santa-2026-cluster-destroy-lns-hyperwalk-c20 | Apache 2.0 | text (their attached dataset was not downloaded) |
| omralinovtllama/santa-2026-20-dead-ends-measured-lb-124-486 | Apache 2.0 | text (a copy of goodpjw's file, no method) |
| xinzex/santa-2026-cross-cone-cascade-lb-125-061 | Apache 2.0 | pulled for reference; already analysed in round 11 |
| goodpjw2008 triwalk (kaggle/engines/tri/triwalk.cpp, our patched copy) | Apache 2.0 | bench baseline |
| Kaggle API kernel listings (competition santa-2026, by date and by votes) | n/a | titles and dates only |

Other notebooks were pulled into `dl/` (prvsiyan, alexchilton, zhurunda, kiyotomokuroda x2, mzishran, sefacicek46
beam-dict, leoprovorov single-agent, asteriospanoras, viktorbarbarich animated, two more sid0sid) but only their
metadata line or first cell was looked at; nothing from them is used above except kiyotomokuroda's title number.

## 7. Files

- `NOTES.md` - this file.
- `scripts/forensics.py`, `scripts/pairs.py`, `scripts/history.py` - the tables in sections 1 and 4.
- `scripts/bench.py`, `scripts/lnscheck.py` - bench driver and LNS I/O check.
- `scripts/pull.sh`, `scripts/extract.py`, `scripts/md.py` - notebook pull and text extraction (run with `python3 -I`).
- `data/store_43c95b1.json` and three older store snapshots, `data/improved.json`, `data/pairs.json`, `data/pull2.log`.
- `bench/{tri_cur,lns_cur,tri_old,lns_old}/log.jsonl`, `bench/lns_*/variants.txt` (engine by-product), `bench/bin/`.
- `dl/` - one directory per download (notebook JSON + extracted text, dataset zip, API listings, `lns_src/lns.cpp`).
