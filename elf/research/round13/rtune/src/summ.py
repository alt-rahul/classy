# summ.py ARM_PREFIX... : per arm (tag prefix like b60_s1) recovered = start - final best, per CPU-h, improved runs
import sys, os, re, glob, collections
H = '/home/user/classy/elf/research/round13/rtune/out/'
def runs(prefix):
    out = {}
    for f in sorted(glob.glob(H + prefix + '_*.cpu')):
        tag = os.path.basename(f)[:-4]; k = tag[len(prefix) + 1:]
        cpu = sum(map(float, open(f).read().split()[:2]))
        err = open(H + tag + '.err').read().splitlines()
        m = None
        for l in err:
            if l.startswith(('D ', 'X ', 'E ', '#', '  t ')): continue
            mm = re.search(r'(scored_\d+) (\d+) -> (\d+)\s*$', l)
            if mm: m = mm
        if not m: out[k] = (None, cpu, 0); continue
        a, b = int(m.group(2)), int(m.group(3))
        ev = [l.split() for l in err if l.startswith('E ')]
        out[k] = (a - b, cpu, len(ev))
    return out
if __name__ == '__main__':
    allk = set(); R = {}
    for p in sys.argv[1:]: R[p] = runs(p); allk |= set(R[p])
    for p in sys.argv[1:]:
        r = R[p]; rec = sum(v[0] or 0 for v in r.values()); cpu = sum(v[1] for v in r.values()); imp = sum(1 for v in r.values() if v[0])
        print('%-16s runs %2d  recovered %3d  improved %2d  cpu %6.0f  per CPU-h %6.1f  | %s' % (p, len(r), rec, imp, cpu, rec / cpu * 3600 if cpu else 0,
              ' '.join('%s:%s' % (k[-4:], r[k][0]) for k in sorted(r))))
