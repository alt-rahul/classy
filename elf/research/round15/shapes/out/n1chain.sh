cd /home/user/classy/elf/research/round15/shapes
while kill -0 2267 2>/dev/null; do sleep 10; done
nice -n 10 timeout 700 python3 src/n1sat.py /home/user/classy/elf/research/round14/frontier/data/store_531da57.json scored_0701,scored_0635 280 n1_ctl > out/n1_ctl.log 2>&1
