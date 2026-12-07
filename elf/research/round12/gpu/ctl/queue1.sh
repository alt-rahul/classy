#!/bin/bash
cd /home/user/classy/elf/research/round12/gpu
while pgrep -f "run_ctl.sh /home/user/classy/elf/research/round10/learn/tw_inst" > /dev/null; do sleep 20; done
ctl/run_ctl.sh ctl/tw_var ctl/g1 60 1 --rb 0.85 --deep 0 --g1 1 --pu0 0.02 --pu1 0.0005
ctl/run_ctl.sh ctl/tw_var ctl/g2 60 1 --rb 0.85 --deep 0 --pu0 0.02 --pu1 0.0005
ctl/run_ctl.sh ctl/tw_var ctl/full 60 1 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005
