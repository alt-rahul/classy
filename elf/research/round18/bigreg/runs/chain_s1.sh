#!/bin/bash
while pgrep -f "chain_c1.sh" > /dev/null || pgrep -f "batch.sh 3 runs/c1.jobs" > /dev/null; do sleep 10; done
cd /home/user/classy/elf/research/round18/bigreg && scripts/batch.sh 3 runs/s1.jobs > runs/s1.batch.log 2>&1
