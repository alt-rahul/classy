#!/bin/bash
# synthetic data: stock walk (tw_learn, no bias) on stale programs, trajectory dumps.  usage: run_syn.sh SECONDS SEED
cd /home/user/classy/elf/research/round12/learn; mkdir -p out/syn
for f in data/syn_in/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  nice -n 15 ./tw_learn --cpu --time $1 --seed $2 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose --traj data/syn_traj_s$2.txt --tgap ${3:-3000} < $f > out/syn/out_${k}_s$2.txt 2> out/syn/log_${k}_s$2.txt
done
