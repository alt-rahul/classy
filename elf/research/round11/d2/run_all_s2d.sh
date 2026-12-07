#!/bin/bash
# stage 2 part 4: same-binary stock control on the 20 Nov programs, seed 1 (tw_d2 --d2 0), after part 3
cd /home/user/classy/elf/research/round11/d2
while kill -0 19935 2>/dev/null; do sleep 5; done
./run_s2.sh s2/in20_stock /home/user/classy/elf/research/round10/learn/in20 60 1 0
