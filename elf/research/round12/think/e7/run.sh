#!/bin/bash
# E7: funnel samples per CPU: same total CPU, different numbers of heat/cool cycles (each cycle restarts from the best set)
cd /home/user/classy/elf/research/round12/think/e7
while [ ! -f ../e6/DONE ]; do sleep 5; done
for k in 0010 0002; do for cy in 2 8 24 60; do
  nice -n 15 ./tw_cy --cpu --time 96 --seed 1 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --cycles $cy --verbose --dump tr_c$cy --dgap 100 < in_$k.txt > out_${k}_c$cy.txt 2> log_${k}_c$cy.txt
done; done
echo done > DONE
