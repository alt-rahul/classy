#!/bin/bash
# compact progress line of the head-to-head (steps done, last step, BEST events in F / generation / L logs)
cd /home/user/classy/elf/research/round12/lineage; O=${1:-h2h}
echo "steps $(wc -l < $O/cpu.tsv) last $(tail -1 $O/cpu.tsv | cut -f1,3) | BEST F $(cat $O/F/log_* 2>/dev/null | grep -c ^BEST) G $(cat $O/L/glog_* 2>/dev/null | grep -c ^BEST) L $(cat $O/L/log_* 2>/dev/null | grep -c ^BEST)"
