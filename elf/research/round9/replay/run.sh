#!/bin/bash
# Replay control (round 9 red team, direction 1): triwalk live annealing for 2.5 h from the 27 Nov public programs of
# 4 independent puzzles; the public frontier took the same programs down by 6-7 instructions since then.
cd /home/user/classy/elf/research/round9/replay
BIN=/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/tw_replay
run() { nice -n 5 $BIN --time 9000 --seed $2 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --trace 150 --verbose < in_$1.txt > out_$1.txt 2> log_$1.txt; }
(run scored_0239 11; run scored_0848 13) &
(run scored_0702 12; run scored_0107 14) &
wait
