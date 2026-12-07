#!/bin/bash
# stage 2 queue part 3 (budget cut): after the random-like d2 arm (4 puzzles), stock seed 2 on the same 4, then the 28 Nov
# control at 200 CPU-s with the d2 oracle called at half the T4 rate (every 0.56 walk-s)
cd /home/user/classy/elf/research/round11/d2
while kill -0 19329 2>/dev/null; do sleep 5; done
L=/home/user/classy/elf/research/round10/learn
./run_s2.sh s2/rand20_stock s2/rand20_6 60 2 0
./run_s2.sh s2/nov28_d2free $L/in 200 1 2 --d2per 0.56
