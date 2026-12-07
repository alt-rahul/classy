"""A/B summary: decomposition arm (out/ab_dec_s*.jsonl) vs baseline reruns (out/q/ab_base_*.err) and bigctl's logged baseline.
python3 -I ab.py [PREFIX]   (default prefix ab_)"""
import sys, glob, json, os, re, collections, math
B = '/home/user/classy/elf/research/round12/decomp/'
pre = sys.argv[1] if len(sys.argv) > 1 else 'ab_'
ctl = json.load(open('/home/user/classy/elf/research/round12/bigctl/control.json'))
dec = collections.defaultdict(dict); wins = []
arms = sys.argv[2].split(',') if len(sys.argv) > 2 else ['dec']
for f in sorted(sum([glob.glob(B + 'out/%s%s_s*.jsonl' % (pre, arm)) for arm in arms], [])):
    tag = os.path.basename(f)[:-6]; s = tag.split('_')[1] + '_' + tag.split('_')[2]; k = tag.split('_')[3]
    recs = [json.loads(l) for l in open(f)]
    summ = [r['summary'] for r in recs if 'summary' in r]
    W = [r for r in recs if 'summary' not in r]
    wins += [dict(r, pid=k, seed=s) for r in W if s.startswith(arms[0] + '_') or len(arms) == 1]
    if summ: dec[k][s] = summ[0]
base = {}
for f in sorted(glob.glob(B + 'out/q/%sbase_*.err' % pre)):
    tag = os.path.basename(f)[:-4]; k = tag.split('_')[-1]
    m = re.search(r'-> (\S+) (\d+) -> (\d+)', open(f).read())
    cpu = sum(float(x) for x in open(B + 'out/q/' + tag + '.cpu').read().split()[:2]) if os.path.exists(B + 'out/q/' + tag + '.cpu') else 0
    if m: base[k] = (int(m.group(2)) - int(m.group(3)), cpu)
seeds = sorted({s for k in dec for s in dec[k]})
print('| puzzle | slack | ' + ' | '.join('dec %s gain (windows, drifts)' % s for s in seeds) + ' | base s31 300 s |')
tot = collections.Counter(); cpu = collections.Counter(); bt = bc = 0
for c in ctl:
    k = c['k'][-4:]; row = ['%s' % c['k'], str(c['slack'])]
    for s in seeds:
        d = dec[k].get(s)
        if d: row.append('%d (%d, %d)' % (d['gain'], d['windows'], d['drifts'])); tot[s] += d['gain']; cpu[s] += d['cpu']
        else: row.append('-')
    if k in base: row.append(str(base[k][0])); bt += base[k][0]; bc += base[k][1]
    else: row.append('-')
    print('| ' + ' | '.join(row) + ' |')
for s in seeds:
    print('%s: gain %d in %.0f CPU-s = %.2f per CPU-h' % (s, tot[s], cpu[s], tot[s] / max(1, cpu[s]) * 3600))
T = sum(tot.values()); C = sum(cpu.values())
print('all arms total: %d in %.0f CPU-s = %.2f per CPU-h' % (T, C, T / max(1, C) * 3600))
print('base reruns: %d in %.0f CPU-s = %.2f per CPU-h' % (bt, bc, bt / max(1, bc) * 3600))
# window-level breakdown
def cell(key):
    g = collections.defaultdict(lambda: [0, 0.0, 0, 0, 0, 0])
    for r in wins:
        x = g[key(r)]; x[0] += 1; x[1] += r['ecpu'] + r.get('scpu', 0)
        res = r.get('res', '')
        if any(b[0] == 'R' for b in r['blocks']): x[2] += 1
        if res.startswith('acc') and r['len'] < r['cur']: x[3] += r['cur'] - r['len']
        if res.startswith('acc') and r['len'] == r['cur']: x[4] += 1
        if res.startswith('schedfail'): x[5] += 1
    return g
for name, key in (('ws', lambda r: r['ws']), ('sel', lambda r: r['sel']), ('tw', lambda r: r['tw'])):
    for v, x in sorted(cell(key).items()):
        print('%-4s %-6s windows %4d cpu %6.0f  R-windows %3d  accepted gain %3d  drifts %3d  schedfail %3d  R per CPU-h %.2f' % (name, v, x[0], x[1], x[2], x[3], x[4], x[5], x[2] / max(1, x[1]) * 3600))
