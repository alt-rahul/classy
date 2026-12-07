#!/bin/bash
# stage 2 queue, strictly one process at a time
cd /home/user/classy/elf/research/round11/d2
L=/home/user/classy/elf/research/round10/learn
./run_s2.sh s2/in20_d2free $L/in20 60 1 2
./run_s2.sh s2/in20_d2free $L/in20 60 2 2
