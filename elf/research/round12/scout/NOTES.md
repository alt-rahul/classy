# Round 12 scout: public engines and tools since 30 Nov, measured against triwalk

Status: FINAL (8 Dec 02:40 UTC). Verdict: KILL for all three measured engines; register fitter = no landing,
complementary only. found/ is empty. CPU used about 3.45 CPU-h of 5.

## Rules followed
- Licences: Apache 2.0 notebooks, CC0 / CC BY / CC BY-SA / MIT / Apache datasets only; "Other" / "Unknown" skipped;
  nothing from the skip-lists in src/refresh_public.py. Every source with URL and licence: SOURCES.md.
- Downloads: plain curl to www.kaggle.com (proxy credential, default User-Agent), one fresh folder per source under
  `dl/` (git-ignored), parsed with `python3 -I`, notebooks dumped to text cells (`src/nbdump.py`), never executed.
  Only engine sources read first were compiled (copies under `src/`).
- CPU: at most 2 engine processes at once, nice 15, budgets in CPU seconds (`src/runq.py`, wait4 rusage).

## Scouting table (one line per candidate)
| candidate | what its search does differently from triwalk | licence | runnable |
|---|---|---|---|
| viktorbarbarich three-free-points (LNS v3, cell 13) | destroy the private cone of 1-2 random roots, repair each broken value with <= 3 new values (pairwise table + MITM), plateau + small uphill, reset to best every 30k its, greedy list-schedule repair when peak > 48 | Apache 2.0 | yes, ported (`src/vblns.cpp`); port = original (same its/s and result, 60 s sanity run) |
| viktorbarbarich rescheduler (SA over pull order and recipes) | register refit of 48-peak programs | output only (CC0 csv), code not public | no |
| viktorbarbarich search-animated / best-programs-explained | video + programs | Apache 2.0 / CC0 | no engine |
| sefacicek46 hyperwalk | triwalk re-implementation + pair-hub rebuild, Pollard factor-offset rebuild, 5-mode Sethi-Ullman scheduler with remat, crossover; wall clock | Apache 2.0 | yes, but a triwalk derivative (author's peers report it loses to the walk at equal CPU); not measured |
| sefacicek46 mega_lns (hyperwalk dataset) | one-shot macro rip of 2-8 target clusters + beam re-synthesis (congruence, big divisor, Pollard rho) | Apache 2.0 | yes; author's ledger: 1,212 ruins, 0 wins; not measured |
| sefacicek46 beam-dict, alexchilton Rudolph, gourabr0y555, co_beam, hcub builders | constructive backward beams (fresh builds, 3-16% above frontier) | Apache 2.0 | yes, builders; not measured (known basin gap) |
| avazaku live-range compactor | Python register passes (hinge moves, retire-together, block transitions) on fixed programs | Apache 2.0 | yes (Python, slow); register-only, store already at 48 |
| ozertuu SOTA portfolio, boruikang live-intel, kindasomethin, mzishran, eldlabl0 | merges / dashboards | Apache 2.0 (ozertuu dataset "Unknown": skipped) | no engine |
| ghazarosbarseghyan91 verified-merge | Python Hcub group rebuild, d3/d4 exact rebuilds, target-group LNS, regpress (triwalk at 49 then repair); bundles triwalk + fit.cpp copies | Apache 2.0 | yes (slow Python); parts covered by fit.cpp test |
| raunakdey07 elf_lns (dataset santa-2026-solver) | destroy 1-3 related targets + exclusive cones, repair by depth <= 3 table or backward beam (y = q*v +- r), joint pair move; no uphill | Apache 2.0 | yes, ported (`src/elflns.cpp`) |
| johntaylorai gpu-io | copies of vb_lns / vb_lns_v3, sin_lns (target-cone LNS), alg_refactor, mitm_cone7, pebble48_flex, triwalk2 | CC0 | yes; covered by the vb port and round 9 pebble test |
| rajakalavala fit.cpp | register fitting of a fixed value set: downset beam (exact if uncut) + graded LNS repair (window exact reorder, derivation switches, relocations, block / cone moves, set swaps that replace a single-use helper and rebuild its reader) | Apache 2.0 | yes (`bin/fit_rk`, driver `src/fitrun.py`) |
| atakanaldemir multiplier frontier (via goodpjw2008 dataset, 7 Dec) | beam over equal-cost graph edits that rewrite several target chains around one paid multiplier ("lanes"), retire all consumers of a scaffold value as a bundle, splice backward slices; own pressure scheduler | Apache 2.0 | yes (`bin/frontier`, plateau driver `src/atkwalk.py`); goodpjw runs it on changed puzzles in his schedule21 |
| goodpjw2008 dag-lns-programs (7 Dec) | his production loop: triwalk takes most CPU; Atakan frontier (3 profiles), Wang Jakie anneal/incremental, Ross Wade slack annealing on changed puzzles; his paired test: triwalk 19-30, Ross Wade 4, elfopt 0 | Apache 2.0 | Wang Jakie + Ross Wade already in our fleet |
| masakane, sid0sid, jazivxt, santiagozazo, kalidenaiarys, ranjeet258 (x2), chenshiyo, zhurunda, mohammedhasanabdulla | OpenMP LNS variant, peephole, triwalk runners, atlases, analysis | Apache 2.0 | variants / analysis only |

## Register fitting (step 3): rajakalavala fit.cpp vs our scheduler (regwall land48, mode super, no spares)
Same inputs, one process each, nice 15. fit.cpp `--lns` (time cap is wall: 150 s = 66-79 CPU-s under load); land48 66 CPU-s.
Positive controls = the store program's own value set (fits 48 by construction) in a random topological order
(`src/mkctl.py`, peak 80-88), given as the hint order to both tools.

| input (start peak) | fit.cpp | land48 |
|---|---|---|
| 0774 store set, order r1 (88) | FIT at 48 in 66 CPU-s (alloc + validate OK, 258) | 50 x 6 after 66 CPU-s |
| 0774 store set, order r2 (80) | NO: 52 peak, 32 over-steps after 79 CPU-s | FIT in 1.1 CPU-s |
| 0450 store set, order r1 (84) | FIT in 9.9 CPU-s (259, valid) | 49 x 1 after 10 CPU-s (stopped at cap) |
| 0470 store set, order r1 (84) | NO (49 x 12) | NO (49 x 4) - not a valid control: the store needs a repeat (239 distinct values for 240 steps) |
- Controls: fit.cpp 2 of 3 valid controls, land48 1 of 3 (land48 was one step from fitting the third): comparable, each wins
  where the other fails. Not a better fitter, but a complementary one.

Near-miss sets (regwall best sets, one value shorter than the store except the 0774 control), 600 s wall each:
| set | start | fit.cpp `--lns` | fit.cpp `--lns --swp 20 --blk 20 --cone 40` (set swaps change the value set) |
|---|---|---|---|
| best_0450_xwalk2 (258, store 259) | 49 x 2 | 49 x 2 (312 CPU-s, 70k windows) | 49 x 2 (320 CPU-s, 392 swap candidates, 146k swap tries) |
| best_0470_xwalk2 (239, store 240) | 49 x 4 | - | 49 x 4 (323 CPU-s) |
| best_0774_xwalk2 (258, store 258; control) | 49 x 2 | - | 49 x 2 (292 CPU-s) |
- No landing: found/ is empty. fit.cpp ends at exactly the levels regwall's xwalk reached (2 / 4 / 2 over-steps), which
  adds evidence that these sets (and their one-swap neighbours) do not fit 48 registers.

## Engines on the 20 Nov control (research/round10/learn/in20, 12 puzzles x 60 CPU-s x seeds 1, 2; same day, same machine)
Arms: `tw` = our production triwalk (`src/tw_prod.cpp` = kaggle/engines/tri/triwalk.cpp, args `--rb 0.85 --deep 0.4
--pu0 0.02 --pu1 0.0005`); `vb` = viktorbarbarich LNS v3 port; `el` = raunakdey07 elf_lns port (kmax 3, no pair move);
`at` = Atakan multiplier frontier in a plateau driver (goodpjw2008's three schedule21 profiles, fresh salt per call).
All R blocks validated at 48 registers by `src/summ.py` (0 invalid).

| arm | seed 1 | seed 2 | per CPU-h | vs tw | improved runs |
|---|---|---|---|---|---|
| tw | 89 | 87 | 440 | 1.00 | 24 / 24 |
| vb | 5 | 2 | 17.5 | 0.04 | 5 / 24 |
| el | 1 | 0 | 2.5 | 0.006 | 1 / 24 |
| at | 0 | 0 (see below) | 0 | 0 | 0 / 24 |
- vb: 140k-450k iterations per 60 s (90k per 60 s wall in the sanity run, identical to the original binary: 90,064 vs
  92,024 its, 0 gains each), a third of them plateau moves; gains are rare and only on puzzles tw also improves more.
- el: 13k-75k iterations, about 70% accepted (equal-length), 1 gain in 24 runs.
- at: every call returns the input (0 equal-length alternatives offered back); the frontier expands 260-1,070 nodes and
  sees 2,000-9,900 equal-cost edits per 60 s but no strict improvement. On a big-control program (0057, 213) it finds
  almost nothing to expand (9 nodes in 9 calls).
- Positive control for the control itself: stock tw recovers 88 per seed (24 / 24 runs improve), so the programs have
  plenty of slack; an engine that finds 0-5 here is 18x to >100x weaker than the walk at equal CPU.

## Engines on the large-program control (research/round12/bigctl/in, 12 puzzles, 170 slack; 120 CPU-s, seed 1)
| arm | recovered | CPU-s | per CPU-h | notes |
|---|---|---|---|---|
| triwalk, patched default (bigctl NOTES, same binary and args) | 7 (2 seeds) | 5,760 | 4.4 (fresh runs 1.6) | about 1.8 expected per 1,440 CPU-s |
| vb | 0 | 1,440 | 0 | 514k iterations, 2,696 register repairs (greedy list schedule) |
| el | 0 | 1,441 | 0 | 28k iterations, 21% accepted |
| at | 0 | 1,454 | 0 | each call expands only the root (51-135 calls per puzzle, 0 equal-cost edits found): inert here |
- One seed only: at 1,440 CPU-s per arm this screen can only see engines >= 3x stock (0 vs 1.8 expected is p ~ 0.17 under
  equal rates). Together with the 20 Nov control (18x to >100x weaker), no engine merits a second seed.
- The container restarted at about 01:40 UTC; the two frontier runs it killed (c20 at_0778_s2, at_0785_s2) were rerun from
  scratch; every other run finished once.

## Recommendation (step 4)
- Add none of vb_lns v3, elf_lns or the Atakan frontier to the Kaggle fleet: at equal CPU they recover 4%, 0.6% and 0% of
  what production triwalk recovers on the 20 Nov control, and 0 on the big control. No integration patch is written
  because nothing passed (the wrapper `src/atkwalk.py` and ports `src/vblns.cpp`, `src/elflns.cpp` follow the runner's
  'elf' protocol already, so a later patch would only be a fleet_config entry).
- Why they lose: all three are destroy/repair or edit-beam searches that only accept strict or equal-cost rewrites of a
  small region; triwalk's value-set walk with uphill moves (pu0 / pu1) and its fast exact re-checks covers the same moves
  many times per second. The public authors' own numbers agree (viktor: ~3 instructions per 32-vCPU machine-hour on the
  frontier, mostly right after restarts; sefacicek46: 0 wins in 1,212 macro ruins; goodpjw2008's paired test: triwalk
  19-30, Ross Wade 4, elfopt 0, and his schedule21 gives the frontier only the freshly changed puzzles).
- Register fitting: keep fit.cpp (`bin/fit_rk`, `src/fitrun.py`) as a second fitter next to land48 in any future landing
  step; it fitted 2 of 3 valid controls from bad orders where land48 fitted 1 of 3 (and vice versa on the third), at
  equal CPU. It does not change the open cases: 0450 / 0470 / 0774 near-miss sets stay at 49 x 2 / 49 x 4 / 49 x 2.

## CPU used (all at nice 15, at most 2 engine processes)
| part | CPU-s |
|---|---|
| 20 Nov control, 4 arms x 2 seeds (96 runs) | 5,786 |
| big control, 3 arms x 1 seed (36 runs) | 4,335 |
| register fitting (fit.cpp 9 runs, land48 4 runs) | 1,623 |
| frontier checks (runs/test) | 123 |
| unlogged: compiles, vb port vs original sanity (2 x 60 s wall), smoke tests, 2 runs killed by the restart | ~500 (estimate) |
| total | ~12,370 = ~3.45 CPU-h |

## Files
- `SOURCES.md` licences and URLs; `dl/` raw downloads (untrusted, git-ignored); `.gitignore`.
- Ports and copies: `src/vb_lns_v3_orig.cpp`, `src/vblns.cpp`, `src/elf_lns_orig.cpp`, `src/elflns.cpp`, `src/fit_rk_orig.cpp`,
  `src/fit_rk.cpp`, `src/atakan/` (verbatim + NOTICE.md), `src/tw_prod.cpp` (copy of production triwalk).
- Drivers (ours): `src/runq.py` (queue, wait4 CPU), `src/summ.py` (validated yields), `src/atkwalk.py` (frontier plateau
  driver), `src/fitrun.py` (fit.cpp + alloc + validate + save), `src/landcmp.py` (land48 same-input comparison),
  `src/mkctl.py` (shuffled-order fitting controls), `src/nbdump.py` (notebook JSON to text cells).
- Job lists: `jobs_c20.txt`, `jobs_c20b.txt`, `jobs_c20c.txt`, `jobs_big1.txt`, `jobs_all1.txt` (what actually ran);
  `jobs_big.txt` (2-seed vb / el plan, not run). Outputs: `runs/c20`, `runs/big`, `runs/fit`, `runs/fitq`, `runs/test`.
