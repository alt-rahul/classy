# Summarise runs: recovered = start length - final best, per arm / seed / puzzle; rollbacks, strong calls, swap/s.
# usage: summ.py PREFIX [PREFIX ...]   (tags out/<prefix>_s<seed>_<pid>.err)
import sys, os, re, json, glob, collections
B = '/home/user/classy/elf/research/round12/bigctl/'
ctl = {r['k'][7:]: r for r in json.load(open(B + 'control.json'))}
def parse(f):
    s = open(f).read(); d = {}
    m = re.search(r'(scored_\d+) (\d+) -> (\d+)\s*$', s)
    if not m: return None
    d['start'], d['best'] = int(m.group(2)), int(m.group(3))
    for key, pat in (('swap', r'swap/s (\d+)'), ('back', r' back (\d+)'), ('fail', r' fail (\d+)'), ('sched', r' sched (\d+)')):
        m2 = re.search(pat, s); d[key] = int(m2.group(1)) if m2 else 0
    m2 = re.search(r'strong (\d+)/(\d+) strongT ([\d.]+)', s); d['strong'] = (int(m2.group(1)), int(m2.group(2)), float(m2.group(3))) if m2 else (0, 0, 0.0)
    d['ev'] = [(float(a), int(b)) for a, b in re.findall(r'^E ([\d.]+) (\d+)$', s, re.M)]
    cpu = f[:-4] + '.cpu'; d['cpu'] = sum(map(float, open(cpu).read().split()[:2])) if os.path.exists(cpu) else 0
    return d
def table(prefixes, detail=True):
    res = {}
    for pre in prefixes:
        for f in sorted(glob.glob(B + 'out/%s_s*_*.err' % pre)):
            tag = os.path.basename(f)[:-4]; m = re.match(r'(.*)_s(\d+)_(\d{4})$', tag)
            if not m or not os.path.exists(f[:-4] + '.cpu'): continue
            d = parse(f)
            if d: res[(m.group(1), int(m.group(2)), m.group(3))] = d
    arms = sorted({a for a, s, k in res}, key=prefixes.index); seeds = sorted({s for a, s, k in res}); ks = sorted({k for a, s, k in res})
    if detail:
        print('%-6s' % 'pid', 'slack', ' '.join('%14s' % ('%s/s%d' % (a, s)) for a in arms for s in seeds))
        for k in ks:
            print('%-6s' % k, '%5d' % ctl[k]['slack'], ' '.join('%14s' % (('%d (b%d)' % (res[(a, s, k)]['start'] - res[(a, s, k)]['best'], res[(a, s, k)]['back'])) if (a, s, k) in res else '-') for a in arms for s in seeds))
    out = {}
    for a in arms:
        per = {}
        for s in seeds:
            v = [res[(a, s, k)] for k in ks if (a, s, k) in res]
            per[s] = (sum(d['start'] - d['best'] for d in v), len(v), sum(d['cpu'] for d in v), sum(d['back'] for d in v), sum(d['strong'][0] for d in v), sum(d['strong'][1] for d in v), sum(d['swap'] for d in v) / max(1, len(v)), sum(1 for d in v if d['best'] < d['start']))
        out[a] = per
        tot = sum(p[0] for p in per.values()); n = sum(p[1] for p in per.values()); cpu = sum(p[2] for p in per.values())
        print('%-8s' % a, ' | '.join('s%d: rec %d (n %d, improved %d, back %d, strong %d/%d, swap/s %.0f)' % (s, p[0], p[1], p[7], p[3], p[4], p[5], p[6]) for s, p in per.items()),
              '| total %d over %d runs, %.0f CPU-s, %.2f per CPU-h' % (tot, n, cpu, tot / max(cpu, 1) * 3600))
    return res
if __name__ == '__main__':
    table(sys.argv[1:])
