#!/bin/bash
while pgrep -f "chain_s1.sh" > /dev/null || pgrep -f "batch.sh 3 runs/s1.jobs" > /dev/null; do sleep 10; done
cd /home/user/classy/elf/research/round18/bigreg && scripts/batch.sh 3 runs/e4.jobs > runs/e4.batch.log 2>&1
