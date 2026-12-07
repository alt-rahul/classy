# Validate JSONL wins from xcone with src/validate.py (exact validator) and compare with a store snapshot.
# usage: python3 -I check.py WINS.jsonl [REV]
import csv, json, subprocess, sys
R = '/home/user/classy/elf'
sys.path.insert(0, R + '/src')
from validate import run as vrun
csv.field_size_limit(10**9)
P = {r['id']: r for r in csv.DictReader(open(R + '/data/puzzles.csv'))}
rev = sys.argv[2] if len(sys.argv) > 2 else 'work'
st = json.load(open(R + '/store/best.json')) if rev == 'work' else json.loads(subprocess.check_output(['git', '-C', R, 'show', rev + ':elf/store/best.json']))
def vals(p, prog):
    r = list(json.loads(p['starting_values'])) + [None] * 48; out = set()
    for op, i, j, d in prog:
        a, b = r[i], r[j]; v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; r[d] = v; out.add(v)
    return out - set(json.loads(p['starting_values']))
for l in open(sys.argv[1]):
    w = json.loads(l); p = P[w['id']]
    err = vrun(json.loads(p['starting_values']), json.loads(p['targets']), int(p['value_limit']), w['prog'], int(p['registers'])) if w['prog'] else 'no program'
    s0 = vals(p, st[w['id']]['prog']); s1 = vals(p, w['prog']) if w['prog'] else set(w['set'])
    print(w['id'], w['tag'], 'len', len(w['prog']), 'set', w['new'], 'store(%s)' % rev, st[w['id']]['len'], 'valid' if err is None else 'INVALID ' + err,
          '| removed', sorted(s0 - s1), 'added', sorted(s1 - s0))
