# why the far-and-low count does not rank variants: time at low excess, share of it far from the incumbent, and how many
# separate far episodes (runs of consecutive qualifying snapshots) there are, per variant (sum over puzzles)
import sys
import numpy as np
sys.path.insert(0, '/home/user/classy/elf/research/round12/proxy')
from pxsum import load
from known import known
K = known(); W = {v: np.mean([sum(r.values()) for r in runs]) for v, runs in K.items()}
for ctl in ('in20', 'in28'):
    runs = load(ctl, '1'); vs = [v for v in runs if v in W]
    common = set.intersection(*[set(runs[v]) for v in vs])
    print('==', ctl, 'puzzles', len(common))
    for v in sorted(vs, key=lambda v: -W[v]):
        ex = []; low = 0; far = 0; ep = 0; n = 0; per = []
        for pid in sorted(common):
            R = runs[v][pid][0]; n += len(R); ex.append(R[:, 3].mean())
            q = (R[:, 3] <= 1) & (R[:, 4] >= 5); low += (R[:, 3] <= 1).sum(); far += q.sum(); per.append(int(q.sum()))
            ep += int(np.sum(q[1:] & ~q[:-1]) + q[0])
        print('  %-8s known %5.1f | mean excess %.2f | at ex<=1 %.1f%% of time, of which far (>=5 shared) %.0f%% | far episodes %4d, mean length %5.1f snapshots | per puzzle %s'
              % (v, W[v], np.mean(ex), 100 * low / n, 100 * far / max(low, 1), ep, far / max(ep, 1), per))
