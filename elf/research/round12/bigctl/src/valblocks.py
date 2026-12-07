# Validate every R / V block in out/*.out with src/validate.run (48 registers); report any program strictly shorter than
# today's store (saved to found/found.json as {id: program_text}).
import sys, os, glob, json, csv
sys.path.insert(0, '/home/user/classy/elf/src')
import validate
csv.field_size_limit(10 ** 9)
B = '/home/user/classy/elf/research/round12/bigctl/'
PZ = {r['id']: r for r in csv.DictReader(open('/home/user/classy/elf/data/puzzles.csv'))}
st = json.load(open('/home/user/classy/elf/store/best.json'))
nR = nV = bad = 0; found = {}
ff = B + 'found/found.json'
if os.path.exists(ff): found = json.load(open(ff))
for f in sorted(glob.glob(B + 'out/*.out')):
    L = open(f).read().split('\n'); k = 0
    while k < len(L):
        t = L[k].split()
        if t and t[0] in ('R', 'V'):
            pid, n = t[1], int(t[3]); prog = [[o, int(i), int(j), int(d)] for o, i, j, d in (L[k + 1 + q].split() for q in range(n))]
            p = PZ[pid]; err = validate.run(json.loads(p['starting_values']), json.loads(p['targets']), int(p['value_limit']), prog, int(p['registers']))
            if err: bad += 1; print('INVALID', f, pid, err)
            if t[0] == 'R': nR += 1
            else: nV += 1
            if not err and n < st[pid]['len'] and (pid not in found or n < len(json.loads(found[pid]))):
                found[pid] = json.dumps(prog, separators=(',', ':')); print('SHORTER THAN STORE', pid, n, st[pid]['len'], f)
            k += n + 1
        else: k += 1
if found: json.dump(found, open(ff, 'w'))
print('R blocks', nR, 'V blocks', nV, 'invalid', bad, 'shorter than store', len(found))
