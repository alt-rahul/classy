#!/bin/bash
# Sequential queue: each line of queue.txt is "NAME SEED TIME INDIR flags..."; a line runs once (ctl/NAME/done_sSEED marks it).
# Lines can be appended while it runs. Stops when no pending line is left.
cd /home/user/classy/elf/research/round12/accept
while true; do
  line=$(while read -r n s t d rest; do [ -z "$n" ] && continue; [[ $n == \#* ]] && continue; [ -f ctl/$n/done_s$s ] || { echo "$n $s $t $d $rest"; break; }; done < queue.txt)
  [ -z "$line" ] && break
  set -- $line; n=$1; s=$2; t=$3; d=$4; shift 4
  ./run_ctl.sh ctl/$n $s $t $d "$@"
done
echo QUEUE_EMPTY $(date)
