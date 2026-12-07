#!/bin/bash
# in-engine re-check of every F/D line of an arm's dumps: cheap schedule (1 x 4000, fresh rng) then strongSchedule(N)
cd /home/user/classy/elf/research/round12/regcheck
arm=$1; N=$2; shift 2
one() { k=$1; nice -n 15 ./tw_rc --cpu --recheck dumps/${arm}_${k}_s1.txt --rtries 1 --riters 4000 --reps 1 --strong $N --emit 1 < in/in_$k.txt > rc/${arm}_${k}_strong$N.txt; }
export -f one; export arm N
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'one {}'
