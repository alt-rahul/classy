#!/bin/bash
# sequential queue (1 core)
cd /home/user/classy/elf/research/round6/replan
while pgrep -f "bq.py 0.25 1 40 bq_out" >/dev/null; do sleep 10; done
python3 bq.py 0,0.25 1 40 bq_m60.jsonl scored_0003,scored_0016,scored_0088,scored_0089,scored_0106,scored_0111 > bq_m60.log 2>&1
