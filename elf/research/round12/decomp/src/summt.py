# Summarise tuning runs: per config prefix, windows with R (strictly shorter sub-program), total gain, end excess, swap/s
import sys, glob, re, os, json, collections
B = '/home/user/classy/elf/research/round12/decomp/out/q/'
pre = sys.argv[1]
by = collections.defaultdict(list)
for f in sorted(glob.glob(B + pre + '*.err')):
    tag = os.path.basename(f)[:-4]
    cfg = tag.split('_')[0] + '_' + tag.split('_')[2]
    txt = open(f).read()
    m = re.search(r'-> (\S+) (\d+) -> (\d+)', txt)
    if not m: continue
    n0, n1 = int(m.group(2)), int(m.group(3))
    tr = [int(x) for x in re.findall(r' cost (\d+) best', txt)]
    sw = re.search(r'swap/s (\d+)', txt)
    out = open(B + tag + '.out').read()
    cpu = sum(float(x) for x in open(B + tag + '.cpu').read().split()[:2])
    by[cfg].append(dict(tag=tag, gain=n0 - n1, n0=n0, endx=(tr[-1] - n0) if tr else None, swap=int(sw.group(1)) if sw else 0, V='V ' in out, cpu=cpu))
for c, L in sorted(by.items()):
    g = [x['gain'] for x in L]; ex = [x['endx'] for x in L if x['endx'] is not None]
    print('%-8s runs %3d cpu %6.0f  R-windows %2d  gain %3d  mean end excess %.2f  swap/s %5.0f  V %d' % (c, len(L), sum(x['cpu'] for x in L), sum(1 for x in g if x > 0), sum(g),
          sum(ex) / max(1, len(ex)), sum(x['swap'] for x in L) / len(L), sum(x['V'] for x in L)))
    if '-v' in sys.argv:
        for x in L:
            if x['gain'] > 0: print('   ', x['tag'], x['n0'], '->', x['n0'] - x['gain'])
