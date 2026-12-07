"""Stage 2 summary: per arm directory and seed, instructions recovered, d2 per-call statistics, and whether improvements follow
accepted d2 moves more often than the walk's base rate. usage: summ_s2.py DIR [DIR...]"""
import sys, re, glob, math, collections
def parse(fn):
    t = open(fn).read(); r = {'best': [], 'calls': [], 'fn': fn}
    m = re.search(r'(scored_\d+) (\d+) -> (\d+)\s*$', t.strip().split('\n')[-1])
    if not m: return None
    r['pid'], r['len0'], r['len'] = m.group(1), int(m.group(2)), int(m.group(3))
    m2 = re.search(r'prop/s (\d+) .*?\| .*', t); last = t.strip().split('\n')[-1]
    ps = re.search(r'prop/s (\d+)', last); r['props'] = None
    for l in t.split('\n'):
        if l.startswith('BEST'):
            d = {'c': int(l.split()[1]), 't': float(re.search(r' t (\S+)', l).group(1))}
            mm = re.search(r' prop (\d+)', l); d['prop'] = int(mm.group(1)) if mm else None
            mm = re.search(r' d2anc (\d+)', l); d['anc'] = int(mm.group(1)) if mm else 0
            d['ctx'] = l.split(' ctx ')[1].split()[0] if ' ctx ' in l else ''
            r['best'].append(d)
        elif l.startswith('D2CALL'):
            g = dict(zip(l.split()[1::2], l.split()[2::2])); g['t'] = float(g['t']); r['calls'].append(g)
    md = re.search(r'd2 calls/noX/found/acc/lat/up/drop/rev (\S+) hits (\d+) capped (\d+) .* d2T (\S+) build (\S+) probe (\S+)', last)
    r['d2'] = [int(x) for x in md.group(1).split('/')] + [float(md.group(4))] if md else None
    mt = re.search(r'\| prop/s (\d+)', last)
    if mt and r['calls']: pass
    r['totprop'] = None
    return r
for d in sys.argv[1:]:
    for sd in ('1', '2'):
        R = [x for x in (parse(f) for f in sorted(glob.glob(d + '/log_*_s%s.txt' % sd))) if x]
        if not R: continue
        rec = sum(x['len0'] - x['len'] for x in R)
        print('%s seed %s puzzles %d recovered %d  [%s]' % (d, sd, len(R), rec, ' '.join('%s:%d' % (x['pid'][-4:], x['len0'] - x['len']) for x in R)))
        nb = sum(len(x['best']) for x in R); nd2 = sum(1 for x in R for b in x['best'] if b['ctx'] == 'd2'); nanc = sum(1 for x in R for b in x['best'] if b['anc'] > 0)
        print('   BEST events %d, made by a d2 move %d, in a state holding d2-introduced values %d' % (nb, nd2, nanc))
        if R[0]['d2']:
            tot = [sum(x['d2'][i] for x in R) for i in range(8)]; d2T = sum(x['d2'][8] for x in R)
            built = [c for x in R for c in x['calls'] if int(c['f']) >= 3]
            dts = [float(c['dt']) for c in built]
            print('   d2 calls %d, no X with f>=3 %d, rebuild found %d, accepted %d (lateral %d, uphill %d, strict %d), reverted %d; d2 CPU %.0f s (%.3f s per call with a search)' % (tuple(tot) + (d2T, sum(dts) / max(1, len(dts)))))
            fd = collections.Counter(int(c['f']) for c in built); print('   f of searched calls', sorted(fd.items()), ' bestc-f of found:', sorted(collections.Counter(int(c['bestc']) - int(c['f']) for c in built if int(c['bestc']) >= 0).items()))
            # improvement within N proposals after an accepted d2 move vs the base rate of BEST events per proposal
            for N in (10**5, 10**6, 10**7):
                hit = acc = 0; exp_ = 0.0
                for x in R:
                    props = [int(c['prop']) for c in x['calls'] if 'prop' in c]
                    if not props: continue
                    P = max(props + [b['prop'] or 0 for b in x['best']]); rate = len([b for b in x['best'] if b['prop'] is not None]) / max(1, P)
                    for c in x['calls']:
                        if int(c['res']) >= 1:
                            acc += 1; p0 = int(c['prop'])
                            if any(b['prop'] is not None and p0 < b['prop'] <= p0 + N for b in x['best']): hit += 1
                            exp_ += 1 - math.exp(-rate * N)
                if acc: print('   accepted d2 moves followed by a new best within %.0e proposals: %d of %d (base-rate expectation %.1f)' % (N, hit, acc, exp_))
