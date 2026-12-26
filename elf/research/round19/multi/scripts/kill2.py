"""kill test driver: universe once, then neighbourhood sweep; repeat while it gains."""
import sys, json, time
sys.path.insert(0, '/home/user/classy/elf/research/round19/multi/scripts')
import jln
from dag import load_puzzles, defs_of, gc
sys.path.insert(0, '/home/user/classy/elf/src')
import validate
P = load_puzzles()
ids = sys.argv[1].split(','); K = int(sys.argv[2]); tl = float(sys.argv[3]); outp = sys.argv[4]
maxc = int(sys.argv[5]) if len(sys.argv) > 5 else None
ev = {}
for l in open('/home/user/classy/elf/research/round19/moves/runs/events.jsonl'):
    e = json.loads(l)
    if e['pid'] in ids and e['old']['len'] - e['new']['len'] >= 3 and e['date'] >= '2026-12-22': ev[e['pid']] = e
res = []
lg = lambda s: print('  ', s, flush=True)
for pid in ids:
    e = ev[pid]; p = P[pid]; S = set(p['sv']); t0 = time.time()
    print('==', pid, e['date'], e['old']['len'], '->', e['new']['len'], flush=True)
    prog = e['old']['prog']; out = dict(pid=pid, old_len=len(prog), public_new_len=e['new']['len'], rounds=[])
    cur = prog
    while True:
        D, order = defs_of(cur, p['sv'], p['nreg']); D = gc(D, p['targets'], S)
        rec = jln.build_universe(p['sv'], D, p['targets'], p['limit'], 150, 150, lg)
        cs = sorted(D)
        if maxc: cs = cs[::maxc]
        newD, stats = jln.sweep(p['sv'], D, p['targets'], rec, K, tl, lg, centres=cs)
        stats['nodes'] = len(rec); stats['recipes'] = sum(len(v) for v in rec.values()); out['rounds'].append(stats); lg(stats)
        if newD is None: break
        np_ = jln.to_prog(p['sv'], newD, order, p['nreg'])
        if np_ is None: out['sched_fail'] = True; break
        err = validate.run(p['sv'], p['targets'], p['limit'], np_, p['nreg'])
        if err: out['check_err'] = err; break
        cur = np_
    out['new_len'] = len(cur); out['secs'] = round(time.time() - t0)
    if len(cur) < len(prog): json.dump(cur, open(outp + '.' + pid + '.prog.json', 'w'))
    print('  ', out, flush=True); res.append(out)
    json.dump(res, open(outp, 'w'), indent=1)
