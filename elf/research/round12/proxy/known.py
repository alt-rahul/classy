# known 20 Nov control win counts (60 CPU-s per puzzle, seed 1 unless noted) from other agents' logs (read-only)
import re, glob
R = '/home/user/classy/elf/research/'
SRC = {'stock': [R + 'round10/learn/c20_stock:1', R + 'round12/accept/ctl/stock:1', R + 'round10/learn/c20_stock:2'],
       'ccap2': [R + 'round12/accept/ctl/ccap2:1'], 'ccap4': [R + 'round12/accept/ctl/ccap4:1'], 'ccap8': [R + 'round12/accept/ctl/ccap8:1'],
       'g1': [R + 'round12/gpu/ctl/g1:1'], 'g2': [R + 'round12/gpu/ctl/g2:1'], 'rb0': [R + 'round12/gpu/ctl/rb0:1']}
def per_puzzle(d, sd):
    out = {}
    for f in glob.glob('%s/log_*_s%s.txt' % (d, sd)):
        t = open(f).read(); m = re.search(r'(scored_\d+) (\d+) -> (\d+)', t)
        if m: out[m.group(1)] = int(m.group(2)) - int(m.group(3))
    return out
def known(extra=None):
    """variant -> list of {pid: gain} runs (complete runs only: 12 puzzles)"""
    src = dict(SRC)
    for d in glob.glob(R + 'round12/accept/ctl/*'):   # every finished accept-agent variant (seed 1)
        v = d.rstrip('/').split('/')[-1]
        if v not in src: src[v] = [d + ':1']
    src.update(extra or {}); res = {}
    for v, L in src.items():
        runs = []
        for s in L:
            d, sd = s.rsplit(':', 1); pp = per_puzzle(d, sd)
            if len(pp) == 12: runs.append(pp)
        if runs: res[v] = runs
    return res
if __name__ == '__main__':
    for v, runs in known().items(): print(v, [sum(r.values()) for r in runs])
