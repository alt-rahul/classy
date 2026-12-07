# Pick 50 random-like ('rand') and 50 structured ('pure') puzzles by kaggle/queues.py pclass (copied here), fixed seed.
import collections, csv, json, random
R = '/home/user/classy/elf'
csv.field_size_limit(10**9)
fam = {r['id']: r['fam'] for r in csv.DictReader(open(R + '/kaggle/families.csv'))}
P = {r['id']: json.loads(r['targets']) for r in csv.DictReader(open(R + '/data/puzzles.csv'))}
def pclass(t, f):   # = kaggle/queues.py pclass
    if f == 'independent': return 'rand'
    if len(t) < 20 or f == 'tiny': return 'small'
    c = collections.Counter(len(str(x)) for x in t)
    return 'rand' if any(c.get(k, 0) >= 12 for k in (12, 15, 18)) else 'pure'
cl = collections.defaultdict(list)
for pid in sorted(P): cl[pclass(P[pid], fam.get(pid))].append(pid)
rng = random.Random(20261207)
pick = {'rand': sorted(rng.sample(cl['rand'], 50)), 'pure': sorted(rng.sample(cl['pure'], 50))}
print({k: len(v) for k, v in cl.items()})
json.dump(pick, open(R + '/research/round11/xcone/pick.json', 'w'), indent=0)
print(' '.join(pick['rand'] + pick['pure']))
