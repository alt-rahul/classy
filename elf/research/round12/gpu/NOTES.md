# round12/gpu - GPU annealer (triwalk swap + rebuild, one chain per warp)

Status (7 Dec 2026, 19:40 UTC): NOT MEASURED ON A GPU. The Kaggle GPU slots were busy for the whole 2 h push window
(0 GPU-hours used). CPU-side work is complete: CPU reference at stock's per-proposal yield, 32-lane SIMT emulation
clean after a lane-race fix, production kernel scripts (kern/elf-g01.py, kern/elf-g02.py) and a Colab bundle
(colab/) ready. Verdict pending the first real GPU session.

## Design (gw.h)
- One chain per warp; the same source compiles as CUDA (warp width 32) and as plain C++ with warp width 1 (the CPU
  reference `gw_cpu`, exactly the GPU algorithm, single chain). All lanes hold the same RNG state, so control flow is
  warp-uniform; inner loops over the value set / triple list / candidate lists are split over lanes with
  ballot + popc compaction.
- State per chain (struct Chain, 35 KB, global memory) plus a hot part in shared memory (bloom bitmap, packed
  degree counters, support partners, flags, scratch: 4 KB per warp). Pair table (value -> number of one-op
  derivations from pairs of V) per chain in global memory: open addressing with atomicCAS insert, counts with an
  "in candidate list" flag bit, a lazily cleaned candidate list (values with count >= 2), rebuilt at 0.6 load.
- Moves (as triwalk): swap = sample w with >= 2 derivations, add, try to remove one removable partner of the supports
  of the values w helps (filtered by "critical" partners), prune cascade, pruneAll every 64 accepted swaps; anneal
  acceptance pUp = pu0 * (pu1/pu0)^f (0.02 -> 0.0005 over a run); rebuild every 16 iterations (phase 1: up to 6
  tentative removals with x free; phase 2 when f >= 2 or (f == 1 and an up-move is allowed, 1 in 4)): g = 1 one new
  value w in S1(K) with x = w op a; g = 2 two new values x = w2 op a, w2 = w1 op b, w1 in S1(K).
  S1(K) membership is counted exactly from the pair table minus the relations through D = V \ K (no S1 build);
  checked against brute force (`dbg_rb.cpp`, 0 mismatches).
- Deep step (ported 7 Dec, `--deep 0.4` = stock): product near-misses x = A*B +- R and the chains (w1 op w2) op a,
  ((w1 op c) op b) op a with 3-4 new values (stock take semantics). Differences from stock: the S1 list is S1(V)
  (pair-table keys with count >= 1) plus K, sorted per call with a warp radix sort, and the w1 scan is capped
  (`--dscan`, 16384). Not ported: the rare "two values of S1(K)" rebuild offers.
- The 48-register schedule stays on the host: chains report their best set; the host driver schedules it with
  triwalk's scheduler and checks it with the rules of src/validate.py; the Kaggle script re-validates every program.

## Files
- `gw.h` engine; `gwhost.h` host side (chain setup, scheduling, referee, exhaustive invariant check).
- `gw_cpu.cpp` CPU reference driver (`--propmap` gives each puzzle the same proposal budget as stock).
- `gw_kern.cu` device kernels; `gw_gpu.cpp` host driver (CUDA driver API through dlopen, no toolkit needed on the
  host; `--emu K` runs the chains on the host to test the driver without a GPU).
- `kernel_tmpl.py` Kaggle script template (builds with nvcc, NVRTC fallback; runs a plan; validates; results.json,
  found.json); `mk_kernel.py PLAN OUT` embeds sources + inputs + plan.
- `inputs/`: `ctl20.txt` (20 Nov control, 12 puzzles), `front24a.txt`, `front24b.txt`, `front48c.txt` (frontier pure
  programs from store/best.json, made by `mk_inputs.py`).
- `ctl/`: CPU control runs (stock variants `tw_var*`, results per arm).
- `tools/fake_cuda.h`: lets g++ syntax-check the CUDA path.

## Licences / sources
- triwalk: goodpjw2008, Apache 2.0 (via kaggle/engines/tri/triwalk.cpp, which is embedded in the Kaggle script for
  the host scheduler and the CPU baseline). No downloads were used.

## Portable build (Kaggle, Colab, any Linux + NVIDIA driver + CUDA toolkit)
- `build_run.sh INPUT [driver args]`: nvcc for the detected (or $ARCH) compute capability, g++ host driver, run.
  Flags: `nvcc -O3 -std=c++14 --use_fast_math -arch=sm_XX -cubin -DWPB=4 -DMINB=4 gw_kern.cu` with sm_60 (P100),
  sm_70 (V100), sm_75 (T4), sm_80 (A100), sm_86 (A10), sm_89 (L4), sm_90 (H100); host:
  `g++ -O2 -std=c++17 -I. -I<dir of triwalk.cpp> -o gw_gpu gw_gpu.cpp -ldl`. The host driver uses the CUDA driver
  API through dlopen (libcuda.so.1 only, no toolkit at run time) and loads the cubin named after the device's sm_XX
  (or a .ptx). `--chains 0` sizes the chain count from the occupancy calculator (resident warps), so the same
  command fills a T4, an L4 or an A100. kernel_tmpl.py is only the Kaggle wrapper (paths /kaggle/working).

## Results so far
- 20 Nov control, 60 CPU-s per puzzle, seed 1 (stock = 76 and 70, seed 2 = 60):
  stock without rebuild 18; stock with one-new-value rebuild only 15; stock without the deep step (`--deep 0`) 43.
  So the deep step is worth ~40% of stock's yield here -> ported (deepStep in gw.h).
- CPU reference (gw_cpu, no deep) at stock's proposal budget per puzzle (ctl/propmap60.txt = stock's proposals in
  60 CPU-s, seed 1), all 12 puzzles (gain per puzzle):

      puzzle  gw_cpu  stock --deep 0  stock no rebuild  stock s1  stock s2
      0071      4        2               1                5         7
      0101      1        1               0                7         1
      0385      4        4               3                4         4
      0467      6        6               6                4         5
      0686      3        4               1                3         2
      0749      2        0               0                3         4
      0778      6        6               0               13         7
      0785      6        5               1                6         7
      0831      2        2               1                3         2
      0833      3        2               1                8         6
      0895      3        2               0                7         4
      0940      6        9               4               13        11
      total    46       43              18               76        60

  -> per proposal the port equals stock without the deep step (46 vs 43, noise +-15). gw_cpu runs 20-55k
  proposals/s on one core (stock 85-90k/s): the warp-oriented layout costs ~2-3x on a CPU, as expected.
- With the deep step ported (gw_cpu_deep, `--deep 0.4`, same proposal budget, seed 1), ctl/gwd, gain per puzzle:
  0071 4, 0101 1, 0385 4, 0467 6, 0686 3, 0749 4, 0778 9, 0785 4, 0831 5, 0833 6, 0895 6, 0940 11 = 63
  (stock 76 / 60 for seeds 1 / 2; without deep 46). Deep calls / hits per puzzle 1.4k-5.9k / 0.6k-3.0k, all hits
  accepted. -> per proposal the full port (swap + prune + rebuild + deep) is at stock's level (63 vs 68 mean of
  two stock seeds, seed noise +-15). CPU reference speed 14-51k proposals/s (stock 85-90k), 43 CPU-min in all.
- Deep port check: gw_cpu with deep and invariant checks every 400 iterations: no violations; deep hit rate 39-44%
  (stock ~60%: our S1 list is S1(V) instead of S1(K), and the w1 scan is capped); the deep step costs ~27% of the
  CPU reference's time on 0385 (pair-table scan + 11-pass radix sort per call).
- Kaggle GPU: no session ran. kern/push_retry.py tried to push elf-g01 every 5 min from 16:00 to 18:01 UTC on 7 Dec
  (kern/push_log.txt), only when quota left after reservations (30 h - used - reserved) was >= 1.0 h; every
  attempt was refused with "Maximum batch GPU session count of 2 reached" (the account's two GPU slots were held by
  the user's other project for the whole window; quota left after reservations went from 11.9 h to 10.5 h).
  0 GPU-hours used by this agent. Weekly quota refresh: 12 Dec.
- SIMT emulation of the CUDA path (tools/simt_cuda.h + tools/simt_test.cpp): the WW = 32 code compiled for the CPU,
  each lane a thread with its own registers, every ballot / shuffle / syncwarp a 32-thread barrier, exhaustive chain
  check after every slice. The barrier records per lane the collective kind, the call site and the last 16 call
  sites, and stops with "SIMT DIVERGENCE" when lanes meet at different kinds of collective; a 60 s watchdog reports
  stalls; `-DGW_UNICHECK` adds assertions that values are warp-uniform; `-DONELANE -DGW_DEBUG` runs the same
  harness on the one-lane path.
  Bug found and fixed (7 Dec): write-after-read races between lanes. Several phases test shared state after their
  last collective (pruneZeroed: `if (bitC(u)) continue;`, sample(): reads the pair table and returns) and the next
  phase starts by writing that state without a collective (computeC clears bC, rebuildPairs clears the table,
  loadInit clears the hash, tryRemove writes LV in a new epoch). A fast lane could clear bC before a slow lane had
  tested bitC(u); the slow lanes then entered tryRemove while the others went on to pruneAll (seen on 0071, seeds 7
  and 8, with and without deep, within 10-60 s of emulation). The same hazard is real on Volta and later GPUs
  (independent thread scheduling: T4, A100, L4). Fix: a __syncwarp at the start of computeC, tryRemoveT,
  rebuildPairs and loadInit (cost: a few cycles per call). The earlier unexplained stall (lane 0 inside hdel, one
  collective behind) was most likely a consequence of this divergence; hdel is now bounded anyway (err 16, never a
  hang). After the fix: the two diverging cases run clean, and a sweep of all 12 control puzzles x 3 configurations
  (seeds 7 / 8 with `--deep 0.4`, seed 9 with `--deep 0`; 8 slices x 400 iterations each, with GW_UNICHECK) gave
  288 / 288 slice checks ok, no divergence, no non-uniform value, no stall (51 CPU-min; before the fix 2 of 2
  configurations diverged within 60 s).
- Cost profile from the emulator (warp collectives, a proxy for GPU warp time): a swap proposal is ~250-300
  collectives; one deep call is ~0.5-0.8 M (buildSV scans the whole pair table and radix-sorts 20-40k keys in 11
  passes of 16 ballots). On the control at `--deep 0.4` the deep step is ~1 call per 400-1400 proposals but ~60-85% of
  all collectives (0831 with no deep call: 0.82 M collectives for 2762 proposals; 0101 with 6 calls: 5.1 M). On the
  GPU the deep step is therefore the first thing to optimise (8-bit digits with shared-memory histograms, a sampled
  S1 list, or keeping the sorted list between calls); the g01 plan measures `--deep 0` vs 0.4 throughput directly.
- Frontier register feasibility (the 48-register schedule is checked only on the host, triwalk checks it in the
  walk): gw_cpu with `--feas 20000` on front24a 0185 (125 instructions) and 0691 (119), 60 CPU-s each: 48 / 48
  sampled current sets per puzzle scheduled within 48 registers (average set cost 128-134), so the register wall
  should rarely waste GPU reports on these puzzles. No improvement in 60 s (expected: ~1 event per 40 CPU-min).
- CPU used by this agent: about 5.5 CPU-hours, one core at nice 15 (controls ~2.2 h, emulation ~1.5 h, builds and
  probes the rest). GPU used: 0 h.
- Host driver additions: reports are scheduled while the next slice runs; sets that failed the 48-register schedule
  are cached and the chain may report again; `--runsecs` sets the run length from the measured rate; after every
  validated improvement all chains of that puzzle start their next run from the new best program (`--restart-best`).

## Next step (first GPU session)
1. When a GPU slot is free and quota after reservations is >= 1 h (the weekly refresh is 12 Dec):
   `python3 kern/push_retry.py elf-g01 kern/elf-g01.py 0.5` (30 min session: device check of 160 chains, throughput
   of three builds incl. `--deep 0` / `--rbe 0` variants, 4 min control yield, 10 min frontier yield, stock CPU
   baseline on the same machine). Read results.json (`kapi.kernel_output('elf-g01', ...)`).
   Or run `python3 colab/run_colab.py --quick`, then the full run, on any CUDA GPU.
2. Decision rule (unchanged): PASS if one GPU session-hour gives >= 10x the validated instructions of one CPU
   core-hour on the same inputs; KILL if < 3x after reasonable optimisation. If the deep step dominates GPU time,
   optimise it first (see the cost profile above).
3. If PASS: kern/elf-g02.py (1 h frontier run on front24a + front24b) and the accel-slot instructions in the report.

