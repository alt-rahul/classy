"""python3 -I scripts/build.py X/elf -> data/passes.json : one row per harvested slowcool pass."""
import sys, os, glob, json, csv, collections
H = os.path.dirname(os.path.abspath(__file__)); X = sys.argv[1]
ch = json.load(open(os.path.join(H, '../data/changes.json')))
fam = {r['id']: r for r in csv.DictReader(open(os.path.join(X, 'kaggle/families.csv')))}
NT = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(X, 'data/puzzles.csv')))}
state = json.load(open(os.path.join(X, 'store/kaggle_state_teammate.json')))
hist = {(h['slot'], h['version']): h for h in state['history']}
outs = []; seen = set()
for fn in sorted(glob.glob(os.path.join(X, 'store/kaggle_out*', '*', 'stats.json'))):
    try: js = json.load(open(fn))
    except ValueError: continue
    s = js.get('slowcool')
    if not isinstance(s, dict) or not s.get('puzzles') or js.get('tag') in seen: continue
    seen.add(js['tag']); outs.append((int(js['tag'].rsplit('_', 1)[1]), os.path.basename(os.path.dirname(fn)), js, s))
outs.sort()
ph = collections.defaultdict(list); rows = []
for t0, name, js, s in outs:
    slot, ver = name.rsplit('_v', 1); hh = hist.get((slot, int(ver)), {})
    cpu = collections.Counter(); cpuph = collections.defaultdict(collections.Counter)
    for r in s.get('runs', []): cpu[r[0]] += r[3]; cpuph[r[0]][r[1]] += r[3]
    for k, v in s['puzzles'].items():
        if v.get('state') not in ('done', 'gated', 'partial') and not v.get('a'): continue
        if not v.get('a'): continue
        c = ch[k]; before = [e for e in c if e[0] <= t0]
        rec_e = before[-1]
        best = v.get('best'); rec = v['record']
        gain = max(0, rec - best) if best else 0
        merged = 0
        if gain:
            for i, e in enumerate(c):
                if e[0] > t0 and e[2] == best and e[3].startswith('kg:slowcool'): merged = c[i - 1][2] - best
        a = v['a']; ast = v.get('a_start') or {}
        seeds = [[sd, a[sd], ast.get(sd, 0), (v.get('b') or {}).get(sd)] for sd in a if a[sd] is not None]
        st = v.get('starts') or [v['start']]
        nt = NT[k]
        prev = ph[k]
        rows.append(dict(k=k, name=name, slot=slot[4], t0=t0, T=s['T'], nseeds=s['seeds'], keep=s['keep'], gate=s.get('gate_above'), resume=s.get('resume_above'),
                         state=v.get('state'), rec=rec, starts=st, seeds=seeds, kept=[str(x) for x in v.get('kept') or []], best=best, gain=gain, merged=merged,
                         cpu=cpu[k] / 3600, cpuA=cpuph[k]['A'] / 3600, cpuB=cpuph[k]['B'] / 3600, fam=fam[k]['fam'], nt=nt, ipt=rec / nt if nt else None,
                         rec_age_h=(t0 - rec_e[0]) / 3600, rec_tag=rec_e[3], npass=len(prev), ngain=sum(p['gain'] > 0 for p in prev),
                         prev_gained=(prev[-1]['gain'] > 0) if prev else None, reheat=v.get('reheat'), store_gain=hh.get('gain_store'), kern_cpu=hh.get('cpu_s')))
        ph[k].append(rows[-1])
json.dump(rows, open(os.path.join(H, '../data/passes.json'), 'w'))
print('kernels', len(outs), 'passes', len(rows), 'cpu-h %.1f' % sum(r['cpu'] for r in rows), 'gain', sum(r['gain'] for r in rows), 'merged', sum(r['merged'] for r in rows))
tot = 0; seenk = set()
for t0, name, js, s in outs:
    slot, ver = name.rsplit('_v', 1); hh = hist.get((slot, int(ver)), {})
    m = sum(r['merged'] for r in rows if r['name'] == name); tot += hh.get('gain_store') or 0
    if m != (hh.get('gain_store') or 0): print('  mismatch', name, 'mine', m, 'fleet', hh.get('gain_store'), 'kernel', hh.get('gain_kernel'))
print('fleet gain_store total', tot, 'all-run cpu-h %.1f' % sum(sum(r[3] for r in s['runs']) / 3600 for _, _, _, s in outs))
