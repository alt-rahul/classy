#!/bin/bash
cd /home/user/classy/elf/research/round12/gpu
while pgrep -f "ctl/run_ctl.sh ctl/tw_var" > /dev/null; do sleep 20; done
mkdir -p ctl/gwc
for f in /home/user/classy/elf/research/round10/learn/in20/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  nice -n 15 ./gw_cpu_ctl --propmap ctl/propmap60.txt --seed 1 --verbose < $f > ctl/gwc/out_${k}_s1.txt 2> ctl/gwc/log_${k}_s1.txt
done
