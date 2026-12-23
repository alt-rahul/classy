"""Record history from git: python3 scripts/hist.py REV..  -> data/changes.json
per puzzle [[commit time, commit, len, tag], ...] at each lowering of the record (first commit showing it)."""
import sys, os, json, subprocess
H = os.path.dirname(os.path.abspath(__file__)); ROOT = '/home/user/classy'
revs = {}
for R in sys.argv[1:]:
    for l in subprocess.run(['git', '-C', ROOT, 'log', '--format=%H %ct', R, '--', 'elf/store/best.json'], capture_output=True, text=True, check=True).stdout.split('\n'):
        if l.strip(): revs[l.split()[0]] = int(l.split()[1])
ch = {}; n = 0
for h, t in sorted(revs.items(), key=lambda x: x[1]):
    txt = subprocess.run(['git', '-C', ROOT, 'show', '%s:elf/store/best.json' % h], capture_output=True, text=True).stdout
    try: d = json.loads(txt)
    except ValueError: continue
    n += 1
    for k, v in d.items():
        if not isinstance(v, dict) or 'len' not in v: continue
        c = ch.setdefault(k, [])
        if not c or v['len'] < min(x[2] for x in c): c.append([t, h[:7], v['len'], v.get('tag', '')])
json.dump(ch, open(os.path.join(H, '../data/changes.json'), 'w'))
ts = sorted(revs.values())
print('versions read %d (of %d), first %d, last %d; puzzles %d; changes %d' % (n, len(revs), ts[0], ts[-1], len(ch), sum(len(c) - 1 for c in ch.values())))
