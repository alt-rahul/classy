# Round 19 - gpudeep: a depth 5-7 GPU rebuild oracle inside the gpud2 walk

Agent: gpudeep. Work dir `research/round19/gpudeep/`. Nothing outside it was changed. No git writes, no submissions,
0 Kaggle API calls. Local compute: see "CPU-h used" (1 process, nice 10).

(Draft; filled in as the measurements come in.)

## Kill tests (written before the runs they judge)

- K1 correctness: planted chains in `--selftest` (c = 3 and 6 must be found, c = 7 (3,3) may fail) and every chain
  the oracle returns replays exactly over its pool (`chainOK`, counted as `bad=`). Fail = fix first.
- K2 exact depth <= 5 (threshold from the moves agent's kill test 1, written before my runs): on
  `moves/data/controls.json` at depth 1-5 the oracle finds a chain of at most `depth` instructions on >= 95%.
- K3 depth 6-7 shapes: on the same controls at depth 6-8 with the pool cut to the witness leaves plus 50 (depth 6)
  or 25 (depth 7-8) random pool values, so that the search is complete, >= 90% of the depth-6 entries are found.
  Depth 7 entries whose witness is a (3,3) root split are outside the design and are counted separately.
- K4 (written before the full-pool depth-6 run): on the 29 depth-6 controls with their full pools (87-271 values)
  and the work budget a T4 can spend in about 1 s per query (1e9 work units, see the throughput section), the
  rediscovery must be >= 20%. Below that, depth 6 inside the walk is not worth its GPU time against depth 5, and the
  Kaggle request runs depth 5 only.
