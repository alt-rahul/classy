# Pick 24 'pure' puzzles (kaggle/queues.py pclass, copied), all from the 'shared' family (preferred: highest yield in
# the round 9 red team), excluding the 12 standard control puzzles; fixed seed. Writes ../pick.json.
import collections, csv, json, random
R = '/home/user/classy/elf'
csv.field_size_limit(10**9)
fam = {r['id']: r['fam'] for r in csv.DictReader(open(R + '/kaggle/families.csv'))}
P = {r['id']: json.loads(r['targets']) for r in csv.DictReader(open(R + '/data/puzzles.csv'))}
CTRL = {'scored_' + k for k in '0895 0101 0749 0785 0071 0385 0778 0831 0686 0467 0833 0940'.split()}
def pclass(t, f):   # = kaggle/queues.py pclass
    if f == 'independent': return 'rand'
    if len(t) < 20 or f == 'tiny': return 'small'
    c = collections.Counter(len(str(x)) for x in t)
    return 'rand' if any(c.get(k, 0) >= 12 for k in (12, 15, 18)) else 'pure'
pool = sorted(pid for pid in P if pclass(P[pid], fam.get(pid)) == 'pure' and fam.get(pid) == 'shared' and pid not in CTRL)
rng = random.Random(20261212)
pick = sorted(rng.sample(pool, 24))
st = json.load(open(R + '/store/best.json'))
print(len(pool), 'shared pure (controls excluded)')
print(' '.join('%s:%d' % (p[-4:], len(st[p]['prog'])) for p in pick))
json.dump(pick, open(R + '/research/round12/lineage/pick.json', 'w'), indent=0)
