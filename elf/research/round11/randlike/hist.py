# Build per-puzzle history from sampled versions of ishankarnick/santa-2026-frontier-programs (Apache 2.0; untrusted data, parsed only)
# run: python3 -I hist.py <dir with vN/d.zip> <out.pkl>
import sys, zipfile, csv, io, json, pickle, glob, os, calendar
csv.field_size_limit(10 ** 8)
D, out = sys.argv[1], sys.argv[2]
H = []
for f in sorted(glob.glob(D + '/v*/d.zip'), key=lambda s: int(s.split('/v')[-1].split('/')[0])):
    v = int(f.split('/v')[-1].split('/')[0])
    z = zipfile.ZipFile(f); i = z.getinfo('submission.csv')
    if i.file_size > 2e7: continue
    t = calendar.timegm(i.date_time + (0, 0, 0))
    src = {r['id']: r['source'] for r in csv.DictReader(io.StringIO(z.read('sources.csv').decode()))} if 'sources.csv' in z.namelist() else {}
    progs = {}
    for r in csv.DictReader(io.StringIO(z.read('submission.csv').decode())):
        try:
            p = json.loads(r['program'])
            if isinstance(p, list) and len(p) <= 4096 and all(isinstance(x, list) and len(x) == 4 for x in p): progs[r['id']] = p
        except ValueError: pass
    H.append((v, t, progs, src))
pickle.dump(H, open(out, 'wb'))
print(len(H), 'versions', H[0][0], H[-1][0])
