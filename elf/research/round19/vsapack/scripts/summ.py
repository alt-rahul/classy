"""Summarise data/bench.jsonl (round 19 vsapack): per start and per class, hits, CPU, finds per CPU-h."""
import json, sys, collections
B = '/home/user/classy/elf/research/round19/vsapack/'
f = sys.argv[1] if len(sys.argv) > 1 else B + 'data/bench.jsonl'
R = [json.loads(l) for l in open(f)]
by = collections.defaultdict(dict)
for r in R: by[r['start']].setdefault(r['engine'], []).append(r)
print('| start | class | start len | known | vsa: CPU-s, result, sets below start (min) | slowcool: CPU-s, seed end lengths, result |')
print('|---|---|---:|---:|---|---|')
for s, d in by.items():
    v = d.get('vsa', []); c = d.get('slowcool', [])
    r0 = (v or c)[0]
    vs = '; '.join('%.0f, %s, %d (%s)%s' % (x['cpu'], ('**%d** at %.0f s' % (x['best'], x['first'])) if x['hit'] else 'none',
                                         x['nsets'], x['minset'], ', sched %d/%d' % (sum(t[1] for t in x['tried']), len(x['tried'])) if x['tried'] else '') for x in v)
    cs = '; '.join('%.0f, %s, %s' % (x['cpu'], [q[2] if q[2] is not None else ('V%s' % q[4]) for q in x['seeds']],
                                     ('**%d** at %.0f s' % (x['best'], x['first'])) if x['hit'] else 'none') for x in c)
    print('| %s | %s | %d | %s | %s | %s |' % (s, r0['cls'], r0['n0'], r0['target'], vs or '-', cs or '-'))
print()
agg = collections.defaultdict(lambda: [0, 0, 0.0, 0])
for r in R:
    big = r['n0'] >= 200
    keys = ['200+ (c0217, c0661, c0036, t0217)' if big else '150-199 (the other seven)',
            'controls (c*)' if r['start'].startswith('c') else "today's records (t*)", 'all']
    if r.get('secs', 0) > 600 or (r['engine'] == 'slowcool' and r['seeds'][0][0] >= 3000): keys = ['phase 2 (c0661_212, standard length)']
    for key in keys:
        a = agg[(key, r['engine'])]; a[0] += 1; a[1] += r['hit']; a[2] += r['cpu']; a[3] += sum(1 for _ in r['finds'][:1])
print('| class | engine | starts | hit | CPU-h | hits per CPU-h |')
print('|---|---|---:|---:|---:|---:|')
for (k, e), a in sorted(agg.items()):
    print('| %s | %s | %d | %d | %.2f | %.2f |' % (k, e, a[0], a[1], a[2] / 3600, a[1] / (a[2] / 3600) if a[2] else 0))
print('total CPU-h %.2f' % (sum(r['cpu'] for r in R) / 3600))
