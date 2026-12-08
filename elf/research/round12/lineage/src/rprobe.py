# Random-like probe (generation only): pick 6 'rand' puzzles with the longest store programs (seed-free, deterministic),
# write P blocks to rprobe/in_<pid>.txt and the snapshot rprobe/front.json.
import collections, csv, json, os, sys
sys.path.insert(0, '/home/user/classy/elf/research/round12/lineage/src')
import snap
R = '/home/user/classy/elf'; D = R + '/research/round12/lineage/rprobe'; os.makedirs(D, exist_ok=True)
csv.field_size_limit(10**9)
fam = {r['id']: r['fam'] for r in csv.DictReader(open(R + '/kaggle/families.csv'))}
P = {r['id']: json.loads(r['targets']) for r in csv.DictReader(open(R + '/data/puzzles.csv'))}
def pclass(t, f):
    if f == 'independent': return 'rand'
    if len(t) < 20 or f == 'tiny': return 'small'
    c = collections.Counter(len(str(x)) for x in t)
    return 'rand' if any(c.get(k, 0) >= 12 for k in (12, 15, 18)) else 'pure'
st = json.load(open(R + '/store/best.json'))
rand = sorted((len(st[k]['prog']), k) for k in P if pclass(P[k], fam.get(k)) == 'rand')
pick = [k for _, k in rand[-6:]]
json.dump({k: st[k]['prog'] for k in pick}, open(D + '/front.json', 'w'))
for k in pick: open(D + '/in_%s.txt' % k, 'w').write(snap.pblock(k, st[k]['prog']))
print(' '.join('%s:%d' % (k, len(st[k]['prog'])) for k in pick))
