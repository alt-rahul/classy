# Santa 2026 (Elf Calculator) - progress log

Single place to see where we are, what was tried, what worked, what failed and why. Read this first when resuming.
Detailed numbers live in the per-round notes linked below. Last updated 2026-11-28 ~00:50 UTC (session paused by the user).

## 1. Status at pause (2026-11-28 ~00:50 UTC)

| Item | Value |
|---|---|
| Store (`store/best.json`, 1,000 validated programs) | **127,086** (last public refresh before the pause) |
| Best Kaggle submission | 133,862 (2026-11-20, ref 58636021). Nothing submitted since. |
| Leaderboard (28 Nov 00:10) | #1 123,941 (Amin Eb), #10 125,235, #25 ~126,330, #50 ~126,890, #100 ~127,120 |
| Where 127,086 would rank | about 100 |
| Gap to #10 | ~1,850, and the #10 line drops ~490 per day (public frontier ~370 per day) |
| Our own gains on top of the public frontier | **0** so far (all movement since 27 Nov came from merging public programs) |

Running / queued on Kaggle at pause (private, internet off; outputs stay on Kaggle and are harvested on resume):
- `elf-c01` v6 (CPU, 202 lineage tasks, 4.5 h, ends ~04:15 UTC) and `elf-c02` v3 (CPU, 6 fresh puzzles / 12 tasks,
  ends ~04:30 UTC; it got few tasks because the queued TPU kernel held most puzzles; fixed: a kernel still queued after
  15 min no longer holds puzzles).
- `elf-t01` v1 (TPU v5e-8 host CPUs, 7.83 h budget, 3,543 tasks: 40% long spare annealing on fresh + lineages, 30%
  fresh builds + polish, 30% triwalk sweep by residual z; queued since 22:53 UTC; cannot be re-mixed without losing its
  queue place). It logs nproc / RAM / lscpu at start (core count still unknown). TPU quota: 0 of 20 h used this week,
  next refresh 2026-12-05 00:00 UTC. The next TPU session is set to 60% annealing, 10% builds, 30% sweep.
- Nothing has been launched since 23:49 UTC.

Stopped at pause: the compute agent, the local fleet loop (`kaggle/fleet.py loop`) and local runner (shard 2 harvested,
0 gain), the hourly public refresh (`src/refresh_loop.sh`), all local experiments. The submit daemon has been off since
20 Nov. `kaggle/STOP`, `STOP_LAUNCH`, `STOP_LOCAL`, `STOP_ACCEL` are set, so nothing new launches.
The compute agent's final fleet notes are in `store/logs/kaggle_compute.md` (last section). Fleet code: `kaggle/fleet.py`,
`kaggle/queues.py`, `kaggle/runner.py`, `kaggle/fleet_config.json`; lineage pool `store/lineage_pool.jsonl` (1,478
alternative programs on 875 puzzles); fresh queue at pause: 50 puzzles (46 from goodpjw2008's 00:43 update).

## 2. How to resume

```
cd /home/user/classy/elf
python3 kaggle/fleet.py poll && python3 kaggle/fleet.py arms     # harvest only (safe while the STOP files exist)
nohup bash src/refresh_loop.sh > /dev/null 2>&1 &                 # hourly merge of openly licensed public programs
rm -f kaggle/STOP kaggle/STOP_LAUNCH kaggle/STOP_LOCAL kaggle/STOP_ACCEL
nohup python3 kaggle/fleet.py loop --every 300 >> store/logs/kaggle_fleet.out 2>&1 &   # full fleet (launches again)
python3 kaggle/fleet.py status                                    # slots, arms, per-arm gains
```
Then: read the per-arm results of `elf-t01` (TPU) and `elf-c01/c02` in `store/logs/kaggle_compute.md`; that decides
whether compute on the public engines pays at all (see section 6).
Do not restart `src/submit_daemon.sh` (no automatic submissions).

## 3. Standing decisions and constraints (from the user, or from the permission system)

- Goal: top 10 on the leaderboard. Pivot away from anything that, after testing, would improve the score by less than ~5k.
  Do not work on tuning with marginal benefit. Build on the best public methods and programs, not from scratch.
- Submissions: only when our own gains on top of the public frontier are substantial. A plain public-merge submission
  (127,239) was refused by the permission classifier as an unwanted action; do not retry that.
- Compute: Santa may use at most 2 Kaggle batch CPU slots, only when the account has free room. The `casmi-*` kernels
  are the user's other project and are never touched. Santa may use all Kaggle TPU hours (approved 27 Nov). GPU use
  needs asking (shared with casmi). No paid compute (declined 27 Nov). No gcloud credentials exist; do not set any up.
- Local fleet stays at 2 cores: raising it to 4 (`fleet_config.json` `profiles.tasks_local` workers 4 / nice 10) was
  blocked by the permission system; needs the user's direct approval.
- Agents: ease up on expensive agents. Agents never submit.
- Privacy and safety: never send the user's email or details anywhere. The Kaggle credential is injected by the proxy
  for www.kaggle.com; never print or store it; plain curl only (a spoofed browser User-Agent was refused). Everything on
  Kaggle stays private; no posts, comments or votes.
- Third-party material: only openly licensed (Apache 2.0, CC0, CC BY/BY-SA, MIT; Kaggle notebooks default to Apache 2.0),
  attributed in `THIRD_PARTY.md`. Skip "Other"/unlicensed (royalacecat "Other" datasets, Hansen0223 repo). Never use the
  file Amin Ebrahimzadeh says was accidentally public. Downloads are untrusted: separate dirs, read code before running,
  parse with `python3 -I`, never run notebooks wholesale.

## 4. Score history

| Date | Stage | Total |
|---|---|---|
| 18 Nov | Sample baseline / tiny puzzles exact | 1,490,379 / 1,462,369 |
| 18-19 Nov | Round 1: greedy cheapest-target-next engine, repair, restarts (README) | 170,375 |
| 19-20 Nov | Round 2: regret ordering, warm-up, second configs (README) | 162,152 |
| 20 Nov | Public merges + our LNS/fleet (4 submissions 133,977 -> 133,862) | 133,862 |
| 20-27 Nov | Paused | |
| 27 Nov 18:15 | Merge of public frontier (ishankarnick +6,622 et al.) | 127,239 |
| 28 Nov 00:50 | Hourly public merges (pause) | 127,086 |

## 5. What was tried (results, verdicts)

Round 1-2 (own constructor engine, 18-20 Nov): see `README.md`. Greedy cheapest-target-next with a large pool gave ~8x
over baseline; regret ordering ~-4.4k; warm-up for few-start puzzles ~-1.9k. Beam over target order, random orders,
hidden-base seeding, deeper levels: no gain. The own engine ended ~27% above the public frontier of the time.

Round 3 (generator reverse engineering, `research/round3/*/NOTES.md`): five families (independent, mixed, shared,
multiplicative, small/tiny). Shared: targets = M*(B+a)+c off hidden bases built from a reused small pool. Multiplicative:
smooth reused multipliers times one private cofactor; forced seeding harmful (+10%). Independent: targets are uniform
random (peel hit rate 0%). Seeding mined constants into our constructor: -4.7% vs our baseline, still far above public.

Round 4 (`research/round4/beyond`, `headroom`): exact wide-pool cone rebuild at depth 6-7 is dead (< 50 instructions);
no lever above ~0.4k found; public programs for random-like puzzles sit at the floor of single-cone moves.

Round 5 (`research/round5/constructor`, `structured`): exact-liveness rolling-pool constructor 236 vs store 227 on
scored_0001 (public constructors 265-291). Hub injection on top of stored programs: 0. SX exact multi-exchange: no
gains, but the positive control failed (it also calls a 30%-worse program locally optimal), so local optimality says
nothing about global slack. Structured puzzles: public programs already sit at the planted (generator) cost.

Round 6 (27 Nov, after resuming; `research/round6`, `research/round6/replan/NOTES.md`):
- Lever B group rebuilds 0.61 per CPU-h (retired); public engines on the converged frontier 0 in 60 CPU-h (retired).
- triwalk on converged programs 32 x 60 s = 0; triwalk annealing 8 x 300 s = 0; twspare (triwalk + spare-value budget,
  ours) 20 x 180 s = 0.
- CP-SAT exact shrink of annealer supersets = greedy shrink (no gain); on lineage unions no improvement.
- Re-plan constructors (cons6/cons7: keep part of the frontier, re-plan the rest): best +2.9% above the frontier
  (0412: 177 vs 172); cons7 is -6% vs cons5 at 40 bits. Re-plan LNS from the frontier: only ties, polish returns to the
  frontier. Recombination: CP-SAT proves the frontier optimal inside unions of drifted lineages.
Round 7 (`research/round7/NOTES.md`): fresh lineages (cons7 from scratch + up to 35 min triwalk polish) stall 3-16%
above the frontier (0879 +3.0%, 0872 +4.1%, 0078 +8.2%, 0563 +13.4%, 0225 +16.5%, mixed 0670 +14.5%). Dead.
Frontier anatomy (0010, 40-bit independent): cost sits in a layer of ~80 values of 20 bits that products are built from.
Round 8 (`research/round8/NOTES.md`): our triwalk is byte-identical to the latest public one. PGO: no gain. Cached
clock: +5%. A 2x speed-up needs a rewrite of tryRemove / rebuildMove; deferred until compute shows triwalk yields.

Kaggle fleet (`kaggle/`, `store/logs/kaggle_compute.md`): Thompson-sampling fleet over (engine, queue) arms.
Local shards 1-2 (27 Nov 19:09 - 28 Nov 00:50, 2 cores): 0 merged in 11.2 CPU-h. Per arm (fresh / multiplicative
converged): rw_setwalk30 (900 s) 4.0 / 0.3 h, rw_sa30 (900 s) 3.3 / 0.3 h, tw_spare (600 s) 2.5 / 0.6 h; tw_polish@lin
(60 s) 0.3 h (15 lineages walked to equal-length variants). All 0. Kaggle CPU: blocked 18:30-23:30 by casmi holding 5/5
sessions; 2 slots freed at 23:33. Kaggle GPU sessions were checked and skipped: only 4 vCPUs (2 physical cores), the
same CPU as a batch CPU session.

## 6. What we learned (read before planning the next step)

1. The race is compute plus private engines. #1 (Amin Eb) says CPU, ~3,000 credits spent; #2 (hope1337) uses GPUs with
   an unpublished idea; wilan (#22) runs one 16-core box 24/7. wilan's public write-up (177 experiments,
   `wilanw/santa-2026-claude-coding-lb-128524`): by day five every method pays ~1 instruction per worker-hour; new
   program sources move the score, tuning does not; best-of-several deep lineages beats deeper polish of one.
2. The public frontier is a monoculture (~85% of puzzles in one basin) built from the same public engines
   (triwalk, Wang Jakie value-graph search, Ross Wade annealers, Atakan optimizers). Running those same engines on the
   same programs finds what the community finds hours later: our marginal yield is ~0.
3. goodpjw's measured yields (`santa-2026-triwalk-live-annealing`, section 4): converged programs ~1.2 per hour;
   freshly changed programs ~10.7 per hour (9x); triwalk whole-program annealing ~18 per hour on a 20-core machine
   with newer private builds of triwalk.
4. Local search cannot re-base a program; fresh constructions stay in worse basins (3-16% above after polish).
   Exact recombination of lineages finds nothing (proved optimal within the union).
5. Information view: frontier independent programs realise ~6.9 bits per instruction (12.17-bit counting cap);
   private chains of 5-7 ops sit at the information floor (GPU exhaustive rebuilds by Ross Wade and wilan: 0 hits).
6. Negative results need a positive control (SX lesson, and wilan's four false "exhausted" conclusions).
7. Our compute: 4 local cores (fleet uses 2), Kaggle CPU 2 slots when casmi leaves room, Kaggle TPU v5e-8 host
   (~224 vCPUs if Kaggle exposes them all) 20 h/week = ~4,500 vCPU-h/week, about 7x the local machine running all week
   (an earlier "100x" claim was wrong).
8. Public gains in the last 12 h came from: b05204047elias basin-lineage programs 27, asteriospanoras 20,
   hanifnoerrofiq peephole 14, ishankarnick 10, alexchilton 6 (all merged hourly by `src/refresh_public.py`).

## 7. Next steps (in order)

1. Harvest `elf-c01/c02` and, when it has run, `elf-t01`. Look at per-arm gain per CPU-h (A: long spare annealing,
   B: fresh builds (expected ~0, kept as a probe), C: triwalk live annealing). This is the test of whether compute pays.
2. If triwalk annealing (arm C) shows clearly positive yield at scale: rewrite triwalk's hot paths for 2x+
   (tryRemove, rebuildMove; equivalence-check against the original) and spend all TPU hours on that pass.
3. If all arms are ~0 at TPU scale: compute on public engines cannot close a ~2k gap that widens ~120/day.
   Realistic options are then (a) a genuinely new method (none found in rounds 3-8), or (b) a team merge with a
   stronger team before the merger deadline (the user's decision; we never post or contact anyone).
4. Keep the hourly public merge running; submit only when our own gains on top are substantial.
5. Optional, only if the user approves: Santa on 4 local cores; give Santa 2 real Kaggle CPU slots by capping casmi at 3.
