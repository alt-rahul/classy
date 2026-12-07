"""Real run from the stored programs: exact LNS (and optionally the global solve) per puzzle; any strictly shorter
program that passes the project validator (src/common.check) is written to found/<id>.txt (JSON list, store format)
and recorded in gains.tsv. Never touches store/ or kaggle/.
usage: run.py T_lns T_global id...   (appends to run_rows.jsonl)"""
import time
from common_lat import *
TL, TG = float(sys.argv[1]), float(sys.argv[2])
for pid in sys.argv[3:]:
    st = load_store(); p = P[pid]; prog = st[pid]['prog']; old = len(prog)
    row = {'id': pid, 'old': old}; best = prog
    if TG > 0:
        pr, info = lat.exchange(p, prog, TG, verbose=False)
        row['G'] = {k: info.get(k) for k in ('U', 'recipes', 'status', 'obj', 'bound', 't')}
        if pr is not None and pcheck(p, pr) is None and len(pr) < len(best): best = pr
    if TL > 0:
        t0 = time.time()
        pr, info = lat.lns(p, best, TL, verbose=False)
        row['L'] = {'stats': info['stats'], 'hist': info['hist'], 'wall': round(time.time() - t0, 1)}
        if pcheck(p, pr) is None and len(pr) < len(best): best = pr
    row['new'] = len(best)
    if len(best) < old and pcheck(p, best) is None:
        with open(os.path.join(R, 'found', pid + '.txt'), 'w') as f: json.dump(best, f, separators=(',', ':'))
        with open(os.path.join(R, 'gains.tsv'), 'a') as f: f.write('%s\t%d\t%d\n' % (pid, old, len(best)))
        print('GAIN', pid, old, '->', len(best), flush=True)
    with open(os.path.join(R, 'run_rows.jsonl'), 'a') as f: f.write(json.dumps(row) + '\n')
    print(pid, old, '->', len(best), flush=True)
