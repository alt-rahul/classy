"""Summarise control runs: recovered instructions per run (start length - validated best R block), per arm and seed.

usage: python3 summ.py runs/c20 [runs/big]   (files <arm>_<puzzle>_s<seed>.out/.err/.cpu)
Every R / V block is validated with src/validate.py at 48 registers; an invalid block counts 0 and is reported.
Also lists E-event times (CPU-s) when the engine printed them (--ev).
"""
import collections, glob, json, os, re, sys
ROOT = '/home/user/classy/elf'
sys.path.insert(0, ROOT + '/src')
from validate import run as vrun


def header(path):
    t = open(path).read().split('\n')[0].split()
    k = int(t[2]); sv = list(map(int, t[3:3 + k])); m = int(t[3 + k]); tg = list(map(int, t[4 + k:4 + k + m]))
    return t[1], sv, tg, int(t[4 + k + m]), int(t[6 + k + m])


def blocks(text):
    L = text.split('\n'); i = 0
    while i < len(L):
        t = L[i].split()
        if t and t[0] in ('R', 'V') and len(t) >= 4:
            n = int(t[3])
            yield t[0], t[1], [[a, int(b), int(c), int(d)] for a, b, c, d in (L[i + 1 + j].split() for j in range(n))]
            i += n + 1
        else:
            i += 1


def summarise(d):
    rows = collections.defaultdict(dict); cpu = collections.Counter(); bad = []; evs = collections.defaultdict(list)
    for f in sorted(glob.glob(d + '/*.out')):
        tag = os.path.basename(f)[:-4]
        m = re.match(r'(\w+?)_(\d{4})_s(\d+)$', tag)
        if not m or not os.path.exists(f[:-4] + '.cpu'): continue
        arm, k, seed = m.group(1), m.group(2), int(m.group(3))
        err = open(f[:-4] + '.err').read()
        inp = err.split('\n')[0].split('< ')[-1].strip()
        pid, sv, tg, lim, n0 = header(inp)
        best = n0
        for kind, bid, prog in blocks(open(f).read()):
            e = vrun(sv, tg, lim, prog, 48)
            if e: bad.append((tag, kind, e)); continue
            if kind == 'R': best = min(best, len(prog))
        rows[(arm, seed)][k] = n0 - best
        c = open(f[:-4] + '.cpu').read().split(); cpu[(arm, seed)] += float(c[0]) + float(c[1])
        for l in err.split('\n'):
            if l.startswith('E '): evs[(arm, seed)].append(float(l.split()[1]))
    return rows, cpu, bad, evs


for d in sys.argv[1:]:
    rows, cpu, bad, evs = summarise(d)
    puzzles = sorted({k for r in rows.values() for k in r})
    print(d, 'puzzles', len(puzzles))
    print('arm seed runs  CPU-s  recovered  per-CPU-h  improved-runs | per puzzle')
    for key in sorted(rows):
        r = rows[key]; tot = sum(r.values())
        print('%-4s %d %4d %7.0f %6d %9.1f %5d | %s' % (key[0], key[1], len(r), cpu[key], tot, tot / cpu[key] * 3600 if cpu[key] else 0,
                                                      sum(1 for v in r.values() if v > 0), ' '.join('%s:%d' % (k, r[k]) for k in sorted(r))))
    arms = sorted({a for a, s in rows})
    for a in arms:
        ks = [k for k in rows if k[0] == a]; tot = sum(sum(rows[k].values()) for k in ks); c = sum(cpu[k] for k in ks)
        print('ARM %-4s seeds %s recovered %d CPU-h %.2f per CPU-h %.1f' % (a, [k[1] for k in ks], tot, c / 3600, tot / c * 3600 if c else 0))
    if bad: print('INVALID blocks:', bad)
