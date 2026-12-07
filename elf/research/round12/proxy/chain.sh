#!/bin/bash
# after the validation queue: frontier A/B, then batch 2 (fast engines + ccap8 + pfloor002 on the 20 Nov control)
cd /home/user/classy/elf/research/round12/proxy
while ! grep -q "queue done" q_v13.log; do sleep 15; done
python3 runq.py jobs_front.txt 2 > q_front.log 2>&1
python3 runq.py jobs_v2b.txt 2 > q_v2.log 2>&1
