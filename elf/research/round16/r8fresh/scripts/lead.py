"""Lead check: python3 -I research/round16/r8fresh/scripts/lead.py X/elf
Every harvested slowcool pass: one start / two starts (second = the record of the pass / another lineage); gains;
which start the best seeds came from; CPU-h from the runs list. Also splits by "the pass before gained"."""
import sys, os, glob, json, collections
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
import sc
X = sys.argv[1]
outs = sorted(sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*')))), key=lambda x: int(x[0].rsplit('_', 1)[1]))
hist = collections.defaultdict(list); rows = []
for tag, s in outs:
    cpu = collections.Counter()
    for r in s.get('runs', []): cpu[r[0]] += r[3]
    for k in s.get('done', []) + s.get('partial', []):
        v = s['puzzles'].get(k)
        if not v: continue
        prev = hist[k][-1] if hist[k] else None
        gained = v.get('best') is not None and v['best'] < v['record']
        st = v.get('starts')
        kind = '1 start' if not st else ('2nd=record' if st[1] == v['record'] else '2nd=other')
        # seeds by start
        bys = {0: [], 1: []}
        for sd, L in (v.get('a') or {}).items():
            if L is not None: bys[(v.get('a_start') or {}).get(sd, 0)].append(L)
        fin = dict(v.get('a') or {}); fin.update(v.get('b') or {})
        bestseed = [sd for sd, L in fin.items() if L is not None and L == v.get('best')]
        bsrc = sorted(set((v.get('a_start') or {}).get(sd, 0) for sd in bestseed))
        rows.append(dict(k=k, tag=tag, T=s.get('T'), seeds=s.get('seeds'), done=k in s.get('done', []), state=v.get('state'), kind=kind, gained=gained,
                         gain=(v['record'] - v['best']) if gained else 0, cpu=cpu[k] / 3600, record=v['record'], start=v.get('start'), starts=st,
                         best=v.get('best'), bys=bys, bsrc=bsrc, prev_gained=None if prev is None else prev['gained'], npass=len(hist[k]) + 1,
                         ngain_before=sum(1 for p in hist[k] if p['gained'])))
        hist[k].append(rows[-1])
json.dump(rows, open(os.path.join(H, '../data/passes.json'), 'w'))


def tab(name, sel):
    r = [x for x in rows if sel(x)]
    if not r: print('%-58s 0 passes' % name); return
    h = sum(x['cpu'] for x in r); g = sum(x['gain'] for x in r); n = sum(x['gained'] for x in r)
    print('%-58s passes %3d gated %2d hits %2d (%.0f%%) gain %2d CPU-h %6.1f per CPU-h %.3f' % (name, len(r), sum(x['state'] == 'gated' for x in r), n, 100 * n / len(r), g, h, g / h if h else 0))


print('all harvested passes (completed and partial)')
tab('all', lambda x: True)
for kind in ('1 start', '2nd=other', '2nd=record'):
    tab(kind, lambda x: x['kind'] == kind)
    tab('  ' + kind + ', completed', lambda x: x['kind'] == kind and x['done'])
print('\nby the pass before (the selection that feeds the record-start class)')
for kind in ('1 start', '2nd=other', '2nd=record'):
    for pg, nm in ((None, 'first pass'), (True, 'pass before gained'), (False, 'pass before did not gain')):
        tab('%s | %s' % (kind, nm), lambda x: x['kind'] == kind and x['prev_gained'] is pg)
print('\nrepeat after a gain, by start kind, T 3600 only')
for kind in ('1 start', '2nd=other', '2nd=record'):
    tab('%s | pass before gained | T 3600' % kind, lambda x: x['kind'] == kind and x['prev_gained'] is True and x['T'] == 3600)
print('\nany earlier gain (not only the pass before)')
for kind in ('1 start', '2nd=other', '2nd=record'):
    tab('%s | gained before' % kind, lambda x: x['kind'] == kind and x['ngain_before'] > 0)
    tab('%s | never gained before' % kind, lambda x: x['kind'] == kind and x['ngain_before'] == 0)
print('\n2nd=record passes: seeds at the cut by start (minus the record), and the start of the best seed')
src = collections.Counter(); better = collections.Counter()
for x in rows:
    if x['kind'] != '2nd=record': continue
    a0 = sorted(v - x['record'] for v in x['bys'][0]); a1 = sorted(v - x['record'] for v in x['bys'][1])
    if x['gained']: src[tuple(x['bsrc'])] += 1
    if a0 and a1: better['record start' if min(a1) < min(a0) else 'rough start' if min(a0) < min(a1) else 'tie'] += 1
    print('  %s %-20s T %s seeds %2s pass %d %-7s rec %3d start %s best %+d%s | rough: %s | record: %s | best seed from start %s' % (
        x['k'], x['tag'][4:], x['T'], x['seeds'], x['npass'], x['state'], x['record'], x['starts'], x['best'] - x['record'] if x['best'] else 99, ' GAIN' if x['gained'] else '',
        ' '.join('%+d' % v for v in a0), ' '.join('%+d' % v for v in a1), x['bsrc']))
print('gaining record-start passes, start index of the best seed(s):', dict(src))
print('best seed at the cut:', dict(better))
m0 = [v - x['record'] for x in rows if x['kind'] == '2nd=record' for v in x['bys'][0]]; m1 = [v - x['record'] for x in rows if x['kind'] == '2nd=record' for v in x['bys'][1]]
if m0 and m1: print('mean at the cut minus record: rough-start seeds %+.2f (n %d), record-start seeds %+.2f (n %d); below the record at the cut: rough %d, record %d' % (
    sum(m0) / len(m0), len(m0), sum(m1) / len(m1), len(m1), sum(v < 0 for v in m0), sum(v < 0 for v in m1)))
