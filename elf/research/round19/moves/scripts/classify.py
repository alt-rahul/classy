"""Classify every improvement event as a path of single-target rebuilds on the value DAG.
Writes runs/classified.jsonl"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dag import *
P = load_puzzles()
B = ROOT + '/research/round19/moves/runs/'
A = json.load(open(B + 'attrib.json'))
out = open(B + 'classified.jsonl', 'w')
for line in open(B + 'events.jsonl'):
    e = json.loads(line); p = P[e['pid']]; S = set(p['sv']); tset = set(p['targets']) - S
    Do, _ = defs_of(e['old']['prog'], p['sv']); Dn, _ = defs_of(e['new']['prog'], p['sv'])
    Do = gc(Do, tset, S); Dn = gc(Dn, tset, S)
    rec = dict(pid=e['pid'], date=e['date'], prev_date=e['prev_date'], old_len=e['old']['len'], new_len=e['new']['len'],
               tag=e['new']['tag'], old_tag=e['old']['tag'], src=A.get('%s|%d' % (e['pid'], e['new']['len'])),
               vo=len(Do), vn=len(Dn), added=len(set(Dn) - set(Do)), removed=len(set(Do) - set(Dn)),
               redef=sum(1 for v in Do if v in Dn and Do[v] != Dn[v]), ntarg=len(p['targets']), limit_digits=len(str(p['limit'])))
    # direct options on the real old program
    direct = []
    for ti, t in enumerate(p['targets']):
        if t in S: continue
        r = rebuild_step(Do, Dn, t, tset, S)
        if r is None: continue
        D2, new, rem, pool, k = r
        direct.append(dict(ti=ti, depth=len(new), removed=rem, delta=len(D2) - len(Do), pool=pool, excl=k, shape=shape(new, t),
                           nleaf=len({x for d in new.values() for x in d[1:] if x not in new})))
    rec['direct'] = direct
    # greedy path
    D = Do; path = []
    for _ in range(300):
        best = None
        for ti, t in enumerate(p['targets']):
            if t in S: continue
            r = rebuild_step(D, Dn, t, tset, S)
            if r is None: continue
            key = (len(r[0]) - len(D), len(r[1]))
            if best is None or key < best[0]: best = (key, ti, r)
        if best is None: break
        (dl, c), ti, r = best
        path.append([ti, c, r[2], dl])
        D = r[0]
    rec['path'] = path; rec['end_len'] = len(D)
    out.write(json.dumps(rec) + '\n')
out.close()
