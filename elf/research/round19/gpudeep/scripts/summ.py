"""Summarise otest outputs: rediscovery (1 <= best <= c) by source and depth, and by root split.
usage: python3 summ.py out1 [out2 ...]   (later files override earlier entries with the same name; a trailing r = restricted pool)
SUMM=-v lists the misses."""
import json, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))


def root_split(shape):
    """'tree:((())(()))' -> (2, 2): node counts of the root's two operand subtrees (0 = pool value)."""
    s = (shape or '').split(':', 1)[-1]
    if not s.startswith('('): return None

    def parse(i):   # node at s[i] == '(' -> (size, children sizes, next index)
        i += 1; kids = []
        while s[i] == '(':
            n, _, i = parse(i); kids.append(n)
        return 1 + sum(kids), kids, i + 1
    _, kids, _ = parse(0)
    kids = sorted(kids, reverse=True) + [0, 0]
    return tuple(kids[:2])


def main():
    meta = json.load(open(os.path.join(HERE, '..', 'data', 'otest_meta.json')))
    R = {}
    for fn in sys.argv[1:]:
        for l in open(fn):
            if not l.startswith('O '): continue
            t = l.split(); R[t[1]] = dict(x.split('=', 1) for x in t[2:] if '=' in x)
    tab = collections.defaultdict(lambda: [0, 0, 0.0, 0.0, 0])
    spl = collections.defaultdict(lambda: [0, 0])
    for name, kv in R.items():
        base = name[:-1] if name.endswith('r') and name[:-1] in meta else name
        m = meta[base]; c = int(kv['c']); best = int(kv['best'])
        ok = 1 <= best <= c
        key = (m['src'] + ('-r' if base != name else ''), c)
        t = tab[key]; t[0] += 1; t[1] += ok; t[2] += float(kv['ms']); t[3] += float(kv['cov']) * float(kv.get('lkeep', 1)); t[4] += int(kv['nK'])
        rs = root_split(m.get('shape')); spl[(key[0], c, rs)][0] += 1; spl[(key[0], c, rs)][1] += ok
        if not ok and '-v' in os.environ.get('SUMM', ''): print('miss', name, c, m['shape'], rs, m['bits'], kv.get('cov'), kv.get('lkeep'))
    for key in sorted(tab):
        n, ok, ms, cov, nk = tab[key]
        print('%-8s c=%d  n=%3d  found=%3d (%3.0f%%)  mean %.1f s/query  mean cov x lkeep %.4f  mean nK %.0f' % (key[0], key[1], n, ok, 100.0 * ok / n, ms / n / 1000, cov / n, nk / n))
    if '-s' in os.environ.get('SUMM', ''):
        for key in sorted(spl, key=str): print('  split', key, spl[key])


if __name__ == '__main__':
    main()
