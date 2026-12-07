#!/usr/bin/env python3
"""Score value sets (tw_dump format lines "id tag n v1..vn") with land48_bin --mode batch.
usage: python3 batch.py PID SETS_FILE [--eval 1.5] [--lt N] [--secs S] [--extra ...]
Prints one line per set; if a set fits 48 within the cap, validates it and writes found/<pid>.json."""
import argparse, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import land, common, validate

def run_batch(p, sets_file, lt, evalsecs=1.5, secs=1e9, extra=(), cycles=2):
    land.build_bin()
    T = [t for t in p.targets if t not in set(p.sv)]
    lines = ['%d %d %d %d' % (p.limit, len(p.sv), len(T), lt), ' '.join(map(str, p.sv)), ' '.join(map(str, T)), '0']
    res = subprocess.run([land.BIN, '--mode', 'batch', '--sets', sets_file, '--eval', str(evalsecs), '--evalcycles', str(cycles),
                          '--secs', str(secs)] + list(extra), input='\n'.join(lines) + '\n', capture_output=True, text=True)
    rows, best, steps = [], None, []
    out = res.stdout.strip().split('\n')
    i = 0
    while i < len(out):
        f = out[i].split()
        if f and f[0] == 'SET' and len(f) > 3 and f[3] != 'FAIL':
            rows.append({'idx': int(f[1]), 'tag': f[2], 'n': int(f[4]), 'M': int(f[6]), 'peak': int(f[8]), 'over': int(f[10]),
                         'npeak': int(f[12]), 'E': float(f[14])})
        elif f and f[0] == 'RESULT':
            best = (int(f[1]), int(f[2]))
            steps = [(int(a), b, int(c), int(d)) for a, b, c, d in (x.split() for x in out[i + 1:])]
            break
        i += 1
    return rows, best, steps, res.stderr

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid'); ap.add_argument('sets')
    ap.add_argument('--eval', type=float, default=1.5); ap.add_argument('--lt', type=int); ap.add_argument('--secs', type=float, default=1e9)
    ap.add_argument('--extra', default='')
    a = ap.parse_args()
    P = {q.id: q for q in common.load_puzzles()}; p = P[a.pid]
    st = common.load_store(); lt = a.lt or st[p.id]['len'] - 1
    rows, best, steps, err = run_batch(p, a.sets, lt, a.eval, a.secs, a.extra.split())
    for r in rows:
        print('%(idx)4d %(tag)-28s n %(n)d M %(M)d peak %(peak)d over %(over)d npeak %(npeak)d E %(E).1f' % r)
    if best and best[0] <= 48 and best[1] <= lt:
        prog = land.alloc(p.sv, steps, 48)
        e = validate.run(p.sv, p.targets, p.limit, prog, 48)
        print('FIT: validate %s length %d (store %d)' % (e or 'OK', len(prog), st[p.id]['len']))
        if not e and len(prog) < st[p.id]['len']:
            os.makedirs(os.path.join(HERE, 'found'), exist_ok=True)
            json.dump({p.id: prog}, open(os.path.join(HERE, 'found', p.id + '.json'), 'w'))
            print('PASS saved')

if __name__ == '__main__':
    main()
