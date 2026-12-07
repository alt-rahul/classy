import sys, re, glob, collections
for d0 in sys.argv[1:]:
  for sd in ('1', '2'):
    d = d0; tot = 0; n = 0; ev = collections.Counter(); rows = []
    for f in sorted(glob.glob(d + '/log_*_s%s.txt' % sd)):
        t = open(f).read(); m = re.search(r'(scored_\d+) (\d+) -> (\d+)', t)
        if not m: continue
        n += 1; g = int(m.group(2)) - int(m.group(3)); tot += g; rows.append('%s:%d' % (m.group(1)[-4:], g))
        for l in t.split('\n'):
            if l.startswith('BEST'):
                k = 'swap' if ' ctx swap' in l else ('rb_forced' if 'forced=1' in l else ('rb_deep' if 'deep=1' in l else 'rb'))
                ev[k] += 1
                mm = re.search(r'BEST (\d+) .*maxC (\d+)', l); ev['barrier+%d' % (int(mm.group(2)) - int(mm.group(1)) - 1)] += 1
        h = re.search(r'hub sc/pick/try/acc/gain (\S+)', t)
    if n: print(d, 'seed', sd, 'puzzles', n, 'recovered', tot, ' '.join(rows), dict(ev))
