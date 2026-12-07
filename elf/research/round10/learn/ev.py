import re, glob, sys, statistics as S, collections
for d in sys.argv[1:]:
    rows = []
    for f in glob.glob(d + '/log_*.txt'):
        start = None
        for l in open(f):
            m = re.match(r'BEST (\d+) t (\S+) dist0 (\d+) maxC (\d+) accSinceBest (\d+) ctx (.*)', l)
            if m:
                c = int(m.group(1)); ctx = m.group(6)
                kind = 'swap' if ctx.startswith('swap') else ('deep' if 'deep=1' in ctx else 'rebuild')
                pr = int(re.search(r'prune=(\d+)', ctx).group(1))
                w = int(re.search(r'w=(\d+)', ctx).group(1)) if kind == 'swap' else None
                rows.append((kind, int(m.group(3)), int(m.group(4)) - c, int(m.group(5)), pr, w, c, float(m.group(2))))
    print(d, 'events', len(rows), collections.Counter(r[0] for r in rows))
    print('  drift at event (values not in the start set): median', S.median(r[1] for r in rows), 'min', min(r[1] for r in rows), 'quartiles', S.quantiles([r[1] for r in rows], n=4))
    print('  peak cost above the new best since the previous best: median', S.median(r[2] for r in rows), 'share <= 2:', sum(r[2] <= 2 for r in rows) / len(rows))
    print('  accepted moves since previous best: median', S.median(r[3] for r in rows))
    sw = [r for r in rows if r[0] == 'swap']
    print('  swap events: prune count', collections.Counter(r[4] for r in sw), ' w < 1000:', sum(r[5] < 1000 for r in sw), ' w < 1e6:', sum(r[5] < 10**6 for r in sw), 'of', len(sw))
    print('  time of event: share in the last third of the run (t > 40 s of 60):', sum(r[7] > 40 for r in rows) / len(rows), ' first 10 s:', sum(r[7] < 10 for r in rows) / len(rows))
