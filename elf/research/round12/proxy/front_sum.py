# frontier A/B summary: per run, proxy counts, max shared replaced at excess <= 0 / 1 / 2, per ladder position for tw_rex
import sys, glob, json, os, collections
import numpy as np
sys.path.insert(0, '/home/user/classy/elf/research/round12/proxy')
from pxan import metrics
from pxnov import novelty
for f in sorted(glob.glob('/home/user/classy/elf/research/round12/proxy/runs/front/*/s1/*.npz')):
    v = f.split('/')[-3]; z = np.load(f); R = z['R']; H = z['H']; info = json.loads(str(z['info']))
    m = metrics(R, H, info); nf, ns = novelty(R, z['U'], z['I'], z['O'], info)
    mx = [int(R[R[:, 3] <= e, 4].max()) if (R[:, 3] <= e).any() else -1 for e in (0, 1, 2, 3)]
    occ = [(R[:, 3] <= e).mean() for e in (0, 1, 2)]
    print('%-7s %s L0 %d sh0 %d wins %d snaps %d | P1(e1,k5) %d  e0k5 %d  e1k10 %d  reg_sh %d reg_full %d | max shared replaced at ex<=0/1/2/3: %s | occ ex<=0/1/2 %.3f %.3f %.3f | J5%%/50%% at ex<=1 %s'
          % (v, info['pid'], info['L0'], info['nsh0'], len(info['wins']), len(R), m['inc_e1_k5'], m['inc_e0_k5'], m['inc_e1_k10'], ns, nf, mx, *occ, m['Jq_e1']))
    if v == 'rex':
        for k in range(6):
            q = R[:, 10] == k
            if q.any(): print('        ladder %d: snaps %4d  mean excess %.1f  occ ex<=1 %.3f  max rep at ex<=1 %s  max rep any %d  min J %.2f'
                              % (k, q.sum(), R[q, 3].mean(), (R[q, 3] <= 1).mean(), int(R[q & (R[:, 3] <= 1), 4].max()) if (q & (R[:, 3] <= 1)).any() else '-', int(R[q, 4].max()), R[q, 5].min()))
