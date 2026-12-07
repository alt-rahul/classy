#!/bin/bash
# stage 2 queue part 2 (after part 1): random-like 20 Nov control (6 of the 12 picks, full T4-rate emulation), then the 28 Nov control
cd /home/user/classy/elf/research/round11/d2
while pgrep -f run_all_s2.sh > /dev/null; do sleep 5; done
L=/home/user/classy/elf/research/round10/learn
./run_s2.sh s2/rand20_stock s2/rand20_6 60 1 0
./run_s2.sh s2/rand20_d2free s2/rand20_6 60 1 2
./run_s2.sh s2/rand20_stock s2/rand20_6 60 2 0
./run_s2.sh s2/nov28_d2free $L/in 200 1 2
