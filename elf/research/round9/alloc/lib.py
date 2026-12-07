# shared helpers for the allocation analysis (read-only on the project)
import json, csv, collections, subprocess, os, sys
csv.field_size_limit(10**9)
R = '/home/user/classy/elf'
W = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/alloc_data'
FAM = {r['id']: r['fam'] for r in csv.DictReader(open(R + '/kaggle/families.csv'))}
PZ = {r['id']: r for r in csv.DictReader(open(R + '/data/puzzles.csv'))}
TG = {k: json.loads(r['targets']) for k, r in PZ.items()}

def pclass(k):
    """same rule as kaggle/queues.py pclass: rand / pure / small"""
    t = TG[k]; f = FAM.get(k)
    if f == 'independent': return 'rand'
    if len(t) < 20 or f == 'tiny': return 'small'
    c = collections.Counter(len(str(x)) for x in t)
    return 'rand' if any(c.get(d, 0) >= 12 for d in (12, 15, 18)) else 'pure'

def cls(k):
    """analysis class: family x pclass, independent split by digits"""
    f = FAM.get(k); pc = pclass(k)
    if pc == 'small': return 'small'
    if f == 'independent': return 'indep%d' % len(str(max(TG[k])))
    return '%s-%s' % (f, pc)

def queue(k):
    f = FAM.get(k); pc = pclass(k)
    if f == 'multiplicative': return 'conv_mul'
    return 'conv_pure' if pc == 'pure' else 'conv'

SNAPS = [('bd31540', '2026-11-20 18:34'), ('667991c', '2026-11-27 18:43'), ('1d32806', '2026-11-28 00:55'),
         ('301a3d6', '2026-12-07 02:08'), ('HEAD', '2026-12-07 03:46')]
def snap(h):
    cache = os.path.join(W, 'snap_%s.json' % h)
    if h != 'HEAD' and os.path.exists(cache): return json.load(open(cache))
    if h == 'HEAD': d = json.load(open(R + '/store/best.json'))
    else: d = json.loads(subprocess.check_output(['git', '-C', R, 'show', h + ':./store/best.json']))
    out = {k: v['len'] for k, v in d.items()}
    if h != 'HEAD': json.dump(out, open(cache, 'w'))
    return out

def events():
    """public frontier events (asteriospanoras dataset, Apache 2.0): utc, id, old_len, new_len"""
    out = []
    for r in csv.DictReader(open(W + '/ast/frontier_events.csv')):
        out.append((r['utc'], r['id'], int(r['old_len']), int(r['new_len']), r['author']))
    return out
