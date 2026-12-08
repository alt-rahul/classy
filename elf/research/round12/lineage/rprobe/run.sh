#!/bin/bash
# generation-only probe on 6 long random-like programs: 60 CPU-s each, the h2h generator settings (h2h/GEN.txt)
cd /home/user/classy/elf/research/round12/lineage
GEN="$(cat h2h/GEN.txt)"
for f in rprobe/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  grep -q " -> " rprobe/glog_$k.txt 2>/dev/null && continue
  rm -f rprobe/lin_$k.txt
  nice -n 15 ./tw_lin2 --cpu --time 60 --seed 1 --rb 0.85 --deep 0.4 --gen --verbose $GEN --lin rprobe/lin_$k.txt < $f > rprobe/gout_$k.txt 2> rprobe/glog_$k.txt
done
echo DONE
