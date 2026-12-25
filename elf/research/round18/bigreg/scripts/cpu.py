import glob, json
tot = 0; n = 0; by = {}
for f in glob.glob('/home/user/classy/elf/research/round18/bigreg/runs/*/results.jsonl'):
    for l in open(f):
        r = json.loads(l); s = r['secs'] + r['fin_secs']; tot += s; n += 1
        key = f.split('/')[-2].split('_')[0]; by[key] = by.get(key, 0) + s
print('runs %d, %.2f CPU-h' % (n, tot / 3600), {k: round(v / 3600, 2) for k, v in sorted(by.items())})
