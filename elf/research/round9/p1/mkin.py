# Write P-block inputs (src/pfmt.py text format, as read by triwalk) for puzzle ids from a store snapshot.
# usage: python3 -I mkin.py OUTDIR REV id [id ...]     REV = git revision of store/best.json (667991c = 27 Nov, "HEAD", or "work" for the working copy)
import csv, json, subprocess, sys, os
R = '/home/user/classy/elf'
csv.field_size_limit(10**9)
out, rev, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
st = json.load(open(R + '/store/best.json')) if rev == 'work' else json.loads(subprocess.check_output(['git', '-C', R, 'show', rev + ':./store/best.json']))
P = {r['id']: r for r in csv.DictReader(open(R + '/data/puzzles.csv'))}
for pid in ids:
    p = P[pid]; sv = json.loads(p['starting_values']); t = json.loads(p['targets']); prog = st[pid]['prog']
    s = ['P', pid, str(len(sv))] + [str(x) for x in sv] + [str(len(t))] + [str(x) for x in t] + [p['value_limit'], p['registers'], str(len(prog))]
    open(os.path.join(out, 'in_%s.txt' % pid), 'w').write('\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n')
    print(pid, len(prog))
