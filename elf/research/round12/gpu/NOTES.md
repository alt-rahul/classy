# round12/gpu - GPU annealer (triwalk swap + rebuild, one chain per warp)

Status: in progress (this file is updated as results come in).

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
- Not ported: the deep step (product near-misses, 3-4 new values) and the rare "two values of S1(K)" rebuild offers.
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

## Results so far
- Rebuild matters on the 20 Nov control (60 CPU-s per puzzle, seed 1, stock = 76/70): stock without rebuild 18,
  rebuild with one new value only 15, stock without the deep step: see below.
