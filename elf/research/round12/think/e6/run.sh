#!/bin/bash
# occupancy of excess levels at fixed up-move probability, frontier programs (60-bit rand 0002, 40-bit rand 0010, pure 0895)
cd /home/user/classy/elf/research/round12/think/e6
while pgrep -f 'tw_chk --cpu --time 60 --seed 1 --rb 0.85 --deep 0.4 --pu0 0.001' > /dev/null || [ ! -f ../e5/log_0167_S2.txt ]; do sleep 5; done
pkill -f e5/run.sh; pkill -f 'tw_chk --cpu'
for k in 0002 0010 0895; do for pu in 0.002 0.0003; do
  nice -n 15 ../e4/tw_tr --cpu --time 40 --seed 1 --rb 0.85 --deep 0.4 --pu0 $pu --pu1 $pu --verbose --dump tr_$pu --dgap 50 < in_$k.txt > out_${k}_$pu.txt 2> log_${k}_$pu.txt
done; done
for pu in 0.002 0.0003; do nice -n 15 ../e4/tw_tr --cpu --time 40 --seed 1 --rb 0.85 --deep 0.4 --pu0 $pu --pu1 $pu --verbose --chk 0 --dump trn_$pu --dgap 50 < in_0002.txt > out_0002n_$pu.txt 2> log_0002n_$pu.txt; done
echo done > DONE; echo done > ../e3/DONE_s1
