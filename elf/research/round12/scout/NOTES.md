# Round 12 scout: public engines and tools since 30 Nov, measured against triwalk

Status: IN PROGRESS (numbers below are filled in as runs finish).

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
