"""Replay the greedy path of the events that resolve into (laterals +) one strict single-target rebuild; record the strict step."""
import json, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dag import *
from summ import cls, band, srcname, ev
P = load_puzzles(); B = ROOT + '/research/round19/moves/runs/'
EV = {(json.loads(l)['pid'], json.loads(l)['commit']): l for l in open(B + 'events.jsonl')}
raw = [json.loads(l) for l in open(B + 'events.jsonl')]
out = []
for e, r in zip(ev, raw):
    assert e['pid'] == r['pid']
    if e['date'][:10] < '2026-12-11' or e['old_len'] < 100: continue
    c, x = cls(e)
    if c not in ('single', 'lateral+single', 'shared(uphill,<=4 targets)', 'multi-single'): continue
    p = P[e['pid']]; S = set(p['sv']); tset = set(p['targets']) - S
    D, _ = defs_of(r['old']['prog'], p['sv']); Dn, _ = defs_of(r['new']['prog'], p['sv']); D = gc(D, tset, S); Dn = gc(Dn, tset, S)
    Do = dict(D); nlat = 0; latvals = set()
    for ti, cc, rem, dl in e['path']:
        t = p['targets'][ti]; rr = rebuild_step(D, Dn, t, tset, S)
        new = rr[1]
        if dl < 0:
            def sz(v): return 1 + sum(sz(y) for y in set(new[v][1:]) if y in new) if v in new else 0
            a, b = (new[t][1], new[t][2]) if t in new else (0, 0)
            split = tuple(sorted((sz(a), sz(b) if a != b else 0), reverse=True))
            leaves = {y for d in new.values() for y in d[1:] if y not in new}
            out.append(dict(pid=e['pid'], date=e['date'][:10], src=srcname(e), band=band(e['old_len']), cls=c, depth=cc, removed=rem, split=split,
                            chain=all(sum(1 for y in set(d[1:]) if y in new) <= 1 for d in new.values()), bits=t.bit_length(),
                            nlat_before=nlat, leaves=len(leaves), leaves_from_laterals=len(leaves & latvals), leaves_not_in_old=len([y for y in leaves if y not in Do and y not in S]),
                            ops=''.join(sorted(d[0] for d in new.values()))))
            break
        nlat += 1; latvals |= set(new)
        D = rr[0]
json.dump(out, open(B + 'resolved.json', 'w'))
for o in out: print(o)
C = collections.Counter
print('depth', sorted(C(o['depth'] for o in out).items())); print('split', C((o['depth'], o['split']) for o in out).most_common())
print('chain', sum(o['chain'] for o in out), 'of', len(out)); print('src', C((o['src'], o['depth']) for o in out).most_common())
print('needs lateral values', sum(1 for o in out if o['leaves_from_laterals']), 'bits', sorted(C(o['bits'] // 10 * 10 for o in out).items()))
