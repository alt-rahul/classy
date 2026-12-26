import sys, json
sys.path.insert(0, '/home/user/classy/elf/research/round19/multi/scripts')
import jln
from dag import load_puzzles
sys.path.insert(0, '/home/user/classy/elf/src')
import validate
P = load_puzzles()
ids = sys.argv[1].split(','); tl = int(sys.argv[2]); outp = sys.argv[3]
ev = {}
for l in open('/home/user/classy/elf/research/round19/moves/runs/events.jsonl'):
    e = json.loads(l)
    if e['pid'] in ids and e['old']['len'] - e['new']['len'] >= 3 and e['date'] >= '2026-12-22': ev[e['pid']] = e
res = []
for pid in ids:
    e = ev[pid]; p = P[pid]
    print('==', pid, e['date'], e['old']['len'], '->', e['new']['len'], flush=True)
    out, prog = jln.run(pid, e['old']['prog'], P, tl, log=lambda s: print('  ', s, flush=True))
    out['public_new_len'] = e['new']['len']
    if prog is not None:
        err = validate.run(p['sv'], p['targets'], p['limit'], prog, p['nreg'])
        out['check'] = err; out['new_len'] = len(prog)
        json.dump(prog, open(outp + '.' + pid + '.prog.json', 'w'))
    print('  ', out, flush=True); res.append(out)
    json.dump(res, open(outp, 'w'), indent=1)
