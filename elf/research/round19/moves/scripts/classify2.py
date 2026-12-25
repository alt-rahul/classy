"""Like classify.py but the rebuilt root may be ANY value kept by both programs (target or helper).
Writes runs/classified2.jsonl. Events since 11 Dec on programs of 100+ instructions."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dag import *
P = load_puzzles()
B = ROOT + '/research/round19/moves/runs/'
A = json.load(open(B + 'attrib.json'))
out = open(B + 'classified2.jsonl', 'w')
import random
LINES = open(B + 'events.jsonl').read().split('\n'); LINES = [l for l in LINES if l]
random.Random(19).shuffle(LINES)
for line in LINES:
    e = json.loads(line); p = P[e['pid']]; S = set(p['sv']); tset = set(p['targets']) - S
    if e['date'][:10] < '2026-12-11' or e['old']['len'] < 100: continue
    Do, _ = defs_of(e['old']['prog'], p['sv']); Dn, _ = defs_of(e['new']['prog'], p['sv'])
    Do = gc(Do, tset, S); Dn = gc(Dn, tset, S)
    rec = dict(pid=e['pid'], date=e['date'], commit=e['commit'], old_len=e['old']['len'], new_len=e['new']['len'],
               tag=e['new']['tag'], old_tag=e['old']['tag'], src=A.get('%s|%d' % (e['pid'], e['new']['len'])),
               vo=len(Do), vn=len(Dn), added=len(set(Dn) - set(Do)), redef=sum(1 for v in Do if v in Dn and Do[v] != Dn[v]))
    def options(D):
        res = []
        for x in D:
            if x not in Dn: continue
            r = rebuild_step(D, Dn, x, tset, S)
            if r is None: continue
            res.append((len(r[0]) - len(D), len(r[1]), x, r))
        return res
    direct = []
    for dl, c, x, r in options(Do):
        if dl <= 0:
            direct.append(dict(x=x, is_target=x in tset, depth=c, removed=r[2], delta=dl, pool=r[3], excl=r[4], shape=shape(r[1], x),
                               nleaf=len({y for d in r[1].values() for y in d[1:] if y not in r[1]}), bits=x.bit_length()))
    rec['direct'] = direct
    D = Do; path = []
    for _ in range(400):
        o = options(D)
        if not o: break
        dl, c, x, r = min(o, key=lambda z: (z[0], z[1]))
        path.append([x in tset, c, r[2], dl, x.bit_length()])
        D = r[0]
        if len(D) <= len(Dn): break
    rec['path'] = path; rec['end_len'] = len(D)
    out.write(json.dumps(rec) + '\n'); out.flush()
