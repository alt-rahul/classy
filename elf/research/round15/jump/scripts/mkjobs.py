# usage: python3 -I mkjobs.py starts.csv out_jobs.txt secs seed id [id ...]   (reads untrusted CSV as data only)
import csv, json, sys
csv.field_size_limit(10**8)
S = {r['id']: json.loads(r['program']) for r in csv.DictReader(open(sys.argv[1]))}
secs, seed = sys.argv[3], int(sys.argv[4])
with open(sys.argv[2], 'w') as f:
    for k in sys.argv[5:]:
        p = S[k]; f.write('J %s %s %d %d\n' % (k, secs, seed, len(p)))
        for op, a, b, d in p:
            assert op in '+-*/' and all(isinstance(x, int) and 0 <= x < 48 for x in (a, b, d))
            f.write('%s %d %d %d\n' % (op, a, b, d))
        seed += 1
