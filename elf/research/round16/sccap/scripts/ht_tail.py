# ht_tail.py - natural experiment in round 1: how much faster does one engine process run when only 2 (instead of 4)
# share the kernel's 2 cores x 2 hyperthreads?
# In every kernel the last puzzle's two B coolings (2,160 s each) ran while the other two slots were idle or held one
# 600 s reheat at a time; every other B cooling ran with all 4 slots busy. The engine reports add events per run; divided
# by the run time this is a speed, but it depends on the puzzle. It is normalised here by the puzzle's own rate measured
# locally (det.py with bphase.cfg: one fixed-work cooling over the B phase's range s = 0.158 -> 0.01, CPU time).
# Output: Kaggle adds/s divided by local adds per CPU-second, per puzzle; the last puzzle against the kernel's others.
import json, os, statistics as st, sys
D, rate_tsv = sys.argv[1], sys.argv[2]
loc = {}
for l in open(rate_tsv):
    t = l.rstrip('\n').split('\t'); loc[t[1]] = float(t[5])
allr = []
for fn in sorted(os.listdir(D)):
    if not fn.endswith('stats.json'): continue
    s = json.load(open(os.path.join(D, fn))); sc = s.get('slowcool')
    if not sc: continue
    order = list(sc['puzzles']); last = order[-1]
    # slots busy during the last puzzle's B phase: the B runs themselves + reheats that overlap
    rel = {}
    for k in order:
        b = [r[4] / r[3] for r in sc['runs'] if r[0] == k and r[1] == 'B' and r[4]]
        rel[k] = st.mean(b) / loc[k]
    others = [rel[k] for k in order[:-1]]
    nre = sum(1 for r in sc['runs'] if r[1] == 'R')
    t1 = sc['puzzles'][last]['t1']; a_end = t1 - 2160
    # reheats that ran inside the last B window: they start only once every A seed has started (idle tail)
    ratio = rel[last] / st.median(others)
    allr.append(ratio)
    print('%s: Kaggle/local speed, 4 busy slots: median %.3f (min %.3f max %.3f, n %d); last puzzle %s (2 B runs + reheats in sequence, %d reheats in the kernel): %.3f -> per-process speed-up %.2fx' % (
        fn.split('__')[0], st.median(others), min(others), max(others), len(others), last, nre, rel[last], ratio))
print('per-process speed-up with 2 (to 3) instead of 4 busy slots: %s; median %.2f' % (['%.2f' % x for x in allr], st.median(allr)))
m = st.median(allr)
print('=> 4 processes deliver %.2fx the work of 2 processes (4 / (2 x %.2f)); a third and fourth process each add about %.0f%% of a full core' % (4 / (2 * m), m, 100 * (4 / m - 2) / 2))
