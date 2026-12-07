# Round 12 lineage factory - NOTES (in progress)

Question: is walking our own distant equal-length (or best+1) programs several times more productive than walking the
frontier program, at equal CPU with generation charged to the lineage arm?

## Setup
- Puzzles: 24 'pure' (kaggle/queues.py pclass) from the 'shared' family, 12 control puzzles excluded, seed 20261212
  (`src/pick.py`, `pick.json`). Store snapshot of their programs: `front.json` (store commit 1489e14, 7 Dec 13:51 UTC;
  24 programs, 2,516 instructions, lengths 91-120). Inputs `in/F_<pid>.txt` (`src/snap.py`).
- Stock walker: `tw_inst` = `src/tw_inst.cpp` (unchanged copy of research/round10/learn/tw_inst.cpp, the production
  search with event logging), production flags `--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005`, `--cpu`.
- Generator: `tw_lin` = `src/tw_lin.cpp` (copy of research/round11/xcone/src/tw_dump.cpp + `--gen` mode; moves are the
  stock moves). Jaccard = |A n B| / |A u B| over the computed (non-start) value sets, targets included.

## Log
- 14:45 pilot A (0022, heat/cool/quench cycles, ph 0.005 cap 4, cool to 0.0005 over 10 s, quench): heat reaches
  J 0.65 in < 2 s; the quench lands at +2 most of the time (2 of 8 cycles at +1, J 0.73-0.75). Slow and +2-sticky.
- pilot B (0022, continuous walk, pUp 0.005, cost cap best+2, emit at cost <= best+1 when J <= 0.75 and J <= 0.85 to
  every earlier lineage, >= 500 accepted moves apart): 130 lineages in 60 CPU-s, all at best+1, J 0.72-0.75.
