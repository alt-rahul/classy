#!/bin/bash
# Fault-injection tests of mitmdrv.py run directly in a kernel tree (round 19 mitmpack). Needs runs/smoke (its elfrepo
# tree with built binaries and its ds/programs.csv). Cases:
#   a fail:     mw_mitm exits 1 on every call; ids file has an unknown id   -> error rows, driver goes on, exit 0
#   b deadline: budget 60 s, no time guard (reserve 0, est0 1)              -> engine killed 30 s before the deadline
#   c rblock:   fake walker prints an R block (a shorter program) and a non-closed dump -> walk find merged, setdag error row
#   d kill:     fake walker SIGKILLs its unit                              -> "ended without a unit row", driver goes on
set -u
M=$(cd "$(dirname "$0")/.." && pwd)
T=$M/runs/t4_fault
rm -rf $T; mkdir -p $T
cp -r $M/runs/smoke/elfrepo $T/elfrepo
rm -rf $T/elfrepo/mitmwalk/mw_work_* $T/elfrepo/mitmwalk/runs_* $T/elfrepo/mitmwalk/improved_*
cp $M/package/kaggle/engines/mitmwalk/mitmdrv.py $M/package/kaggle/engines/mitmwalk/mw_lib.py $T/elfrepo/mitmwalk/   # current driver
python3 -B - "$M/runs/smoke/ds/programs.csv" "$T/elfrepo/store/best.json" <<'EOF'
import csv, json, sys
csv.field_size_limit(10 ** 9)
st = {r['id']: {'len': len(json.loads(r['program'])), 'prog': json.loads(r['program']), 'tag': 'kg-start'} for r in csv.DictReader(open(sys.argv[1]))}
json.dump(st, open(sys.argv[2], 'w'), separators=(',', ':'))
print('store reset: scored_0004 len', st['scored_0004']['len'])
EOF
B=$T/elfrepo/mitmwalk
mk() {   # bin dir with real binaries, optionally replacing one
  d=$T/$1; mkdir -p $d
  for b in mw_mitm mw_sched mw_twdump; do ln -sf $B/$b $d/$b; done
}
mk bin_fail; rm $T/bin_fail/mw_mitm; printf '#!/bin/bash\ncat > /dev/null\necho "fake engine failure" >&2\nexit 1\n' > $T/bin_fail/mw_mitm; chmod +x $T/bin_fail/mw_mitm
mk bin_fake; rm $T/bin_fake/mw_twdump; printf '#!/bin/bash\nexec python3 -B %s "$@"\n' $M/scripts/fakewalk.py > $T/bin_fake/mw_twdump; chmod +x $T/bin_fake/mw_twdump
cd $B
run() {  # case, MW_BIN, ids, extra args...
  c=$1; bin=$2; ids=$3; shift 3
  mkdir -p $T/$c; echo "$ids" > $T/$c/ids.txt
  t0=$(date +%s)
  MW_BIN=$bin PYTHONDONTWRITEBYTECODE=1 nice -n 10 python3 -u mitmdrv.py $c 2 $T/$c/ids.txt --seeds 1 --max-seeds 1 --dmax 2 --summary-every 30 "$@" > $T/$c/driver.log 2>&1
  echo "case $c: exit $? after $(( $(date +%s) - t0 )) s"
}
run a_fail $T/bin_fail "scored_0698,scored_9999" --budget 200 --est0 20
run b_deadline $B "scored_0146" --budget 60 --reserve 0 --est0 1
FAKE_MODE=rblock FAKE_RPROG=$M/../../../store/best.json run c_rblock $T/bin_fake "scored_0004" --budget 300 --est0 20 --oracle-start 0
FAKE_MODE=kill run d_kill $T/bin_fake "scored_0698" --budget 120 --est0 20 --oracle-start 0
echo FAULTTEST DONE
