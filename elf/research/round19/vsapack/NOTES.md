# Round 19 - vsapack: should moranzavdi's vsa get idle Kaggle CPU slots?

Agent: vsapack. Work dir `research/round19/vsapack/`. Nothing outside it is changed. No git writes, no submissions,
no kernel pushes, 0 Kaggle API calls. Local compute: 1 process at a time, nice 10.

## 0. Plan and kill tests (written before any run)

### Starts (`data/starts.json`, built by `scripts/mkstarts.py`, every start program passes `common.check`)

| start | puzzle | start len | known shorter | class | today's record | source |
|---|---|---:|---:|---|---:|---|
| c0217_206 | scored_0217 | 206 | 205 | 200+ | 203 | store 23 Dec 16:18; round 18 K3 start (vsa 205 in 1 run; slowcool 1 of 12 T 300 s runs) |
| c0661_212 | scored_0661 | 212 | 211 | 200+ | 209 | controls.json class A c000 (13 Dec) |
| c0036_215 | scored_0036 | 215 | 214 | 200+ | 214 | store event 22 Dec 16:18 (ozertuu) |
| c0594_197 | scored_0594 | 197 | 196 | 150-199 | 196 | controls.json class A c002 (22 Dec) |
| c0725_191 | scored_0725 | 191 | 190 | 150-199 | 190 | controls.json class A c003 (23 Dec) |
| c0257_166 | scored_0257 | 166 | 165 | 150-199 | 165 | controls.json class A c004 (24 Dec) |
| c0508_176 | scored_0508 | 176 | 174 | 150-199 | 173 | store event 23 Dec 16:18 - found by moranzavdi's vsa (a vsa-friendly control) |
| c0965_176 | scored_0965 | 176 | 174 | 150-199 | 174 | store event 23 Dec 15:19 - found by our slowcool fleet (a slowcool-friendly control) |
| t0634_154 | scored_0634 | 154 | (153) | today | 154 | today's record, lowered by goodpjw 25 Dec 22:19 (fresh) |
| t0508_173 | scored_0508 | 173 | (172) | today | 173 | today's record, moranzavdi's vsa 25 Dec 15:18 (fresh) |
| t0217_203 | scored_0217 | 203 | (202) | today | 203 | today's record, goodpjw 24 Dec 09:22 (200+) |

Only 5 class A controls are recent (the other 61 are November programs 15-100 instructions above today's
record, i.e. far easier than any start a kernel sees), so the control set is completed from the store history the
moves agent extracted (`research/round19/moves/runs/events.jsonl`): real store records of 22-23 Dec that the public
lowered within 1-2 days.

### Protocol (same start, same CPU for both engines)

- Budget per start and engine: 600 CPU-s of search, then stop. Stop earlier at the first verified program strictly
  shorter than the start (time to first find). One process at a time, nice 10, CPU time (not wall) on both clocks:
  vsa uses CLOCK_PROCESS_CPUTIME_ID itself; slowcool gets `--cpu 1` (thread CPU clock).
- vsa (Apache 2.0, moranzavdi v44, source from round 18 `x/moran_src/`): one run of 600 s, the author's settings
  (hot 1.0, cold 0.1, rebuild share 0.4, age 10, `-DWW` by set size). Every `V` set below the start is handed at once
  to `sched.cpp` (vsa paused with SIGSTOP meanwhile), 10 CPU-s per new set; scheduler CPU is counted in vsa's total.
  Time to first find = vsa CPU at the `V` line + scheduler CPU so far.
- slowcool (fleongg, Apache 2.0, `kaggle/engines/slowcool`, built by `slowcool_build.sh`): short mode as
  `profile_tasks_slowcool_bigshort.json` (bigreg's recommendation for 200+): seeds of T 300 s, `big.cfg`, `--rb 0.5`,
  `--repair 120`, no B phase; 2 seeds per start (second skipped after a find). Its end repair is counted too.
- Every program goes through `common.check` (src/common.py) before it counts.
- Metrics per engine and class: starts hit, verified programs below the start (and at or below the known shorter
  length), CPU-s, finds per CPU-h, time to first find.

### Kill tests

- **K0 (harness).** Both engines must return a valid, `check`-verified program on a smoke start, and vsa must load
  every start set (no `BAD`). Any invalid program that reaches the referee check is reported; a harness that
  produces one is fixed before anything counts.
- **K1 (vsa works on these starts).** vsa must hit (verified program shorter than the start) on at least 2 of the
  8 control starts. Fewer: vsa gets no slots, no package.
- **K2 (vsa clearly beats slowcool on a class).** In some class (200+: c0217, c0661, c0036, t0217; fresh 150-199:
  the other seven), vsa must hit on at least 2 more starts than slowcool and have at least twice its finds per CPU-h.
  Pass on a class -> package vsa for that class. Fail everywhere -> no package, verdict "no slots for vsa" unless
  K3 below makes the idle-slot case on its own.
- **K3 (idle-slot case, only if K2 fails).** The slots are idle, so the bar for "better than nothing" is lower than
  K2, but it needs evidence on the class where slowcool is known to be dead: if vsa hits on at least 2 of the 4 200+
  starts while slowcool hits on 0 of them, vsa is packaged for 200+ only, with a strict kernel kill rule.
- Positive control for any negative claim: c0217_206 (both engines have hit it before) and c0508_176 / c0965_176
  (each found by one of the two engines in the field).
- Sample size: 11 starts and one 600 s budget each cannot resolve rate differences under about 3x; the verdict
  will say so if the counts are close.

### Phase 2 kill test (added after phase 1, before running it)

Phase 1 (600 CPU-s per engine and start) ended with the same 2 hits for both engines (c0594, c0725) and 0 for both on
all four 200+ starts. The only evidence for vsa at 200+ is one run of the author's standard length (round 18 K3:
2,546 s on c0217_206, 25 sets of 205, one scheduled). So phase 2 tests run length on a second 200+ start with a known
single rebuild: c0661_212, one vsa run of the standard 600 x (212/100)^2 = 2,697 CPU-s against slowcool 9 seeds of
T 300 s (2,700 CPU-s) on the same start. **K4:** vsa long runs count as a 200+ advantage only if vsa returns a
verified 211 and slowcool does not; anything else (both, neither, slowcool only) = no advantage shown.

