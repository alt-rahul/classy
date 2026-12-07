#!/bin/bash
cd /home/user/classy/elf/research/round12/gpu
while pgrep -f "ctl/queue2.sh" > /dev/null; do sleep 20; done
mkdir -p ctl/gwd
for f in /home/user/classy/elf/research/round10/learn/in20/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  nice -n 15 ./gw_cpu_deep --propmap ctl/propmap60.txt --seed 1 --verbose < $f > ctl/gwd/out_${k}_s1.txt 2> ctl/gwd/log_${k}_s1.txt
done
