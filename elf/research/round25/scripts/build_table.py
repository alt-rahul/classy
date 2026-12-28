#!/usr/bin/env python3
"""Build one row per slowcool puzzle-pass from both accounts' kernel outputs (read-only on the stores).
Output: research/round25/passes.json (round 24 builder, history cache extended incrementally)"""
import json, glob, os, re, subprocess, datetime, collections, sys
ROOT = '/home/user/classy'; ELF = ROOT + '/elf'
X = open('/tmp/claude-0/s/149967386956/scratchpad/X_path').read().strip()
OUT = ELF + '/research/round25'
OLD = ELF + '/research/round24/age'
UTC = datetime.timezone.utc

def ts(s): return datetime.datetime.strptime(s, '%Y-%m-%d %H:%M:%S').replace(tzinfo=UTC).timestamp()

# ---- record history from git -------------------------------------------------------------------------------------
cache = OUT + '/hist_cache.json'
if os.path.exists(cache): hist = json.load(open(cache))
else:
    # start from the round 24 cache and add only the store commits made after it (cheap)
    hist = json.load(open(OLD + '/hist_cache.json'))
    tmax = max(e[0] for v in hist.values() for e in v)
    log = subprocess.check_output(['git', '-C', ROOT, 'log', '--reverse', '--format=%H %ct', '--', 'elf/store/best.json'], text=True).split('\n')
    for ln in log:
        if not ln.strip(): continue
        h, ct = ln.split()
        if int(ct) <= tmax: continue
        try: d = json.loads(subprocess.check_output(['git', '-C', ROOT, 'show', h + ':elf/store/best.json']))
        except Exception as e: print('skip', h, e); continue
        for k, v in d.items():
            L = v.get('len'); hh = hist.setdefault(k, [])
            if not hh or hh[-1][1] != L: hh.append([int(ct), L, v.get('tag'), h[:7]])
    json.dump(hist, open(cache, 'w'))

def rec_info(k, rec, t):
    """when did the store first hold length `rec` for k, and with what tag"""
    hh = hist.get(k, [])
    for e in hh:
        if e[1] == rec: return e[0], e[2], 'exact'
    # record never seen in our history (e.g. teammate's own find beaten before sync): first entry with len < rec
    for e in hh:
        if e[1] is not None and e[1] < rec: return e[0], None, 'skipped'
    return None, None, 'missing'

# ---- fleet logs: launches / harvests -----------------------------------------------------------------------------
def parse_log(p):
    L, H = {}, {}
    for ln in open(p, errors='replace'):
        m = re.match(r'- (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) UTC (launched|harvested) (\S+) v(\d+)(?: \[([^\]]*)\])?', ln)
        if not m: continue
        t, kind, name, v, prof = ts(m.group(1)), m.group(2), m.group(3), int(m.group(4)), m.group(5)
        if kind == 'launched': L[(name, v)] = (t, prof)
        else:
            mg = {}
            for a in re.finditer(r'(scored_\d+) (\d+)->(\d+) (\S+)', ln): mg[a.group(1)] = (int(a.group(2)), int(a.group(3)), a.group(4).rstrip(',;'))
            H[(name, v)] = (t, prof, mg)
    return L, H
logs = {'ours': parse_log(ELF + '/store/logs/kaggle_fleet.out'), 'mate': parse_log(X + '/elf/store/logs/kaggle_fleet_teammate.out')}

# ---- kernel outputs ----------------------------------------------------------------------------------------------
fs = sorted(glob.glob(ELF + '/store/kaggle_out/*/stats.json')) + sorted(glob.glob(X + '/elf/store/kaggle_out*/*/stats.json'))
seen, rows, nolog = set(), [], []
for f in fs:
    try: d = json.load(open(f))
    except Exception: continue
    s = d.get('slowcool')
    if not s or d.get('tag') in seen: continue
    seen.add(d['tag'])
    dn = os.path.basename(os.path.dirname(f)); name, v = dn.rsplit('_v', 1); v = int(v)
    t_launch = int(d['tag'].split('_')[1])
    acct = prof = None; merged = {}; t_harv = None
    for a, (L, H) in logs.items():   # the account whose log has this kernel launched within 15 min of the tag time
        if (name, v) in L and abs(L[(name, v)][0] - t_launch) < 900:
            acct, prof = a, L[(name, v)][1]
            if (name, v) in H: t_harv, _, merged = H[(name, v)]
    if acct is None: nolog.append(f)
    cpu = collections.Counter(); nb = collections.Counter()
    for r in s.get('runs', []):
        if r[3]: cpu[r[0]] += r[3]
    for k, p in s['puzzles'].items():
        if p.get('state') not in ('done', 'gated'): continue
        rec = p.get('record'); a = {x: y for x, y in (p.get('a') or {}).items() if y is not None}
        b = {x: y for x, y in (p.get('b') or {}).items() if y is not None}
        rt, rtag, how = rec_info(k, rec, t_launch)
        mg = merged.get(k)
        rows.append(dict(f=f.split('store/')[1], tag=d['tag'], kern=name, v=v, acct=acct, prof=prof, t_launch=t_launch, t_harv=t_harv,
            k=k, state=p['state'], T=s['T'], seeds=s['seeds'], keep=s['keep'], cut=s['cut'], gate=s.get('gate_above'), workers=d.get('workers'),
            record=rec, starts=p.get('starts') or [p.get('start')], a=sorted(a.values()), kept=len(p.get('kept') or []), b=sorted(b.values()),
            a_seed=sorted([int(x), y, (p.get('a_start') or {}).get(x)] for x, y in a.items()), b_seed={x: y for x, y in b.items()},
            best=p.get('best'), t0=p.get('t0'), t1=p.get('t1'), cpu_h=cpu[k] / 3600.0, src=p.get('src'),
            rec_t=rt, rec_tag=rtag, rec_how=how, merged=(mg[0] - mg[1]) if mg and 'slowcool' in mg[2] else 0))
json.dump(rows, open(OUT + '/passes.json', 'w'))
print(len(rows), 'passes from', len(seen), 'kernels; no log match:', len(nolog))
for f in nolog: print('  nolog', f)
print(collections.Counter(r['rec_how'] for r in rows))
