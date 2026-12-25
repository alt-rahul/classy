#!/bin/bash
while pgrep -f "batch.sh 3 runs/e1.jobs" > /dev/null; do sleep 10; done
cd /home/user/classy/elf/research/round18/bigreg && scripts/batch.sh 3 runs/e2.jobs > runs/e2.batch.log 2>&1
