# summarise proxy runs: python3 pxsum.py CONTROL [SEED] [--excl S] [--win T0 T1]
import sys, glob, json, os, itertools
import numpy as np
sys.path.insert(0, '/home/user/classy/elf/research/round12/proxy')
from pxan import metrics
from pxnov import novelty
D = '/home/user/classy/elf/research/round12/proxy/runs'
KEYS = ['reg_sh', 'reg_full', 'inc_e0_k5', 'inc_e0_k10', 'inc_e1_k5', 'inc_e1_k10', 'inc_e1_J65', 'inc_e1_J55', 'occ_e0', 'occ_e1', 'st_e1_k5', 'st_e1_k10']
def load(ctl, seed='1'):
    out = {}
    for d in sorted(glob.glob('%s/%s/*/s%s' % (D, ctl, seed))):
        v = d.split('/')[-2]; r = {}
        for f in sorted(glob.glob(d + '/*.npz')):
            z = np.load(f); r[os.path.basename(f)[:-4]] = (z['R'], z['H'], json.loads(str(z['info'])), (z['U'], z['I'], z['O']) if 'U' in z else None)
        out[v] = r
    return out
def table(runs, excl=0.0, t_lo=0.0, t_hi=1e18, pids=None):
    """variant -> {key: total count, 'cpu': CPU-s, 'wins': instructions gained, per-puzzle dict}"""
    res = {}
    for v, r in runs.items():
        tot = {k: 0 for k in KEYS}; cpu = 0.0; wins = 0; pp = {}
        for pid, (R, H, info, sets) in r.items():
            if pids and pid not in pids: continue
            m = metrics(R, H, info, t_lo, t_hi, excl)
            m['reg_full'], m['reg_sh'] = novelty(R, *sets, info, t_lo=t_lo, t_hi=t_hi, excl=excl) if sets else (0, 0)
            for k in KEYS: tot[k] += m[k]
            cpu += min(info['tend'], t_hi) - t_lo; wins += info['L0'] - info['final']; pp[pid] = m
        tot['cpu'] = cpu; tot['wins'] = wins; tot['n'] = len(pp); tot['pp'] = pp; res[v] = tot
    return res
def spearman(a, b):
    from scipy.stats import spearmanr
    return spearmanr(a, b).correlation
if __name__ == '__main__':
    ctl = sys.argv[1]; seed = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else '1'
    excl = float(sys.argv[sys.argv.index('--excl') + 1]) if '--excl' in sys.argv else 0.0
    runs = load(ctl, seed); T = table(runs, excl)
    print('%-10s %3s %6s %5s ' % ('variant', 'n', 'cpu', 'wins') + ' '.join('%10s' % k for k in KEYS))
    for v, t in sorted(T.items(), key=lambda x: -x[1]['inc_e1_k5']):
        print('%-10s %3d %6.0f %5d ' % (v, t['n'], t['cpu'], t['wins']) + ' '.join('%10.3f' % (t[k] / max(t['cpu'], 1)) for k in KEYS))
