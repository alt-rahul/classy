# Round 19 - multi: joint re-synthesis of the shared layer

Agent: multi. Work dir `research/round19/multi/` only. No git writes, no submissions, 0 Kaggle API calls, no
downloads. `ortools` (Apache 2.0) was installed from PyPI into the session scratch directory for CP-SAT.

## Kill test (written 25 Dec 23:55 UTC, before any run)

- Puzzles (fixed now): scored_0857 (193 -> 190), scored_0204 (191 -> 188), scored_0494 (199 -> 195),
  scored_0594 (200 -> 197), all in store commit f60f6aa (22 Dec 19:21 UTC, the azusa batch as relayed by
  ishankarnick), and scored_0117 (181 -> 177, commit d989f88, 23 Dec 18:18 UTC). These are the five latest
  random-like records of 151+ that fell by 3 or more in one store step. Public drop in total: 17.
- Start: the store record just before that commit (`old` in `research/round19/moves/runs/events.jsonl`).
- Engine: the prototype below (JLN), one process, at most 20 CPU-min per puzzle.
- Pass: a program verified by `validate.run` (the function behind `common.check`) that is at least 2 shorter than
  the start on at least 2 of the 5 puzzles. Close: at least 1 shorter on at least 2 of 5. Anything else: fail.
- Positive control (so that a fail means something): planted joint moves on today's records (see section 3).
  The engine must recover at least 80% of them, otherwise a fail of the kill test says nothing.
