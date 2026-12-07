#!/bin/bash
# compact progress of the head-to-head: steps done, last step, BEST events below the store snapshot per arm (and all BEST
# lines in L runs, incl. those only reaching the store length from a +1 lineage)
cd /home/user/classy/elf/research/round12/lineage; O=${1:-h2h}
python3 -I - $O <<'PY'
import glob, json, re, sys
O = sys.argv[1]; n0 = {k: len(v) for k, v in json.load(open('front.json')).items()}
L = open(O + '/cpu.tsv').read().split('\n'); L = [l for l in L if l]
out = 'steps %d last %s |' % (len(L), ' '.join(L[-1].split('\t')[::2]))
for arm, pat in (('F', '/F/log_*'), ('G', '/L/glog_*'), ('L', '/L/log_*')):
    sub = allb = 0; runs = 0
    for fn in glob.glob(O + pat):
        t = open(fn).read(); m = re.search(r' (scored_\d+) (\d+) -> (\d+)', t)
        if not m: continue
        runs += 1; ref = n0[m.group(1)]; b = [int(c) for c in re.findall(r'^BEST (\d+)', t, re.M)]
        sub += sum(1 for c in b if c < ref); allb += len(b)
    out += ' %s runs %d sub-store %d (all BEST %d)' % (arm, runs, sub, allb)
print(out)
PY
