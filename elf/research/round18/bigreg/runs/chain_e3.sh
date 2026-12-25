#!/bin/bash
while pgrep -f "chain_e2.sh" > /dev/null || pgrep -f "batch.sh 3 runs/e2.jobs" > /dev/null; do sleep 10; done
cd /home/user/classy/elf/research/round18/bigreg && scripts/batch.sh 3 runs/e3.jobs > runs/e3.batch.log 2>&1
