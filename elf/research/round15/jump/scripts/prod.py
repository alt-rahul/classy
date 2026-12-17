# yield statistics from fleongg's experiments/production_runs.csv and improved_puzzles.csv (data only)
import csv, json, sys, collections
sys.path.insert(0, 'src'); import common
X = 'research/round15/jump/dl/ds_fleongg_v2/x/'
P = {p.id: p for p in common.load_puzzles()}
fam = {r['id']: r['fam'] for r in csv.DictReader(open('kaggle/families.csv'))}
R = list(csv.DictReader(open(X + 'experiments/production_runs.csv')))
for r in R:
    for k in ('start_length', 'end_length', 'record_at_that_time', 'seconds'): r[k] = int(r[k])
def cost(r): return r['seconds'] if r['seconds'] == 5760 else 3300   # 25-min rows are best 2 of 8 seeds stopped at 40%: (8*0.4+2*0.6)*1500/2
def zone(k, L): x = L / len(P[k].targets); return '<3.9' if x < 3.9 else '3.9-5' if x < 5 else '5+'
agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0.0, 0.0])
for r in R:
    z = zone(r['id'], r['record_at_that_time'])
    for key in (('all',), ('zone', z), ('secs', r['seconds'], r['hardware']), ('fam', fam[r['id']]), ('len', '<150' if r['record_at_that_time'] < 150 else '150+'), ('zone+len', z, '<150' if r['record_at_that_time'] < 150 else '150+')):
        a = agg[key]; a[0] += 1; a[1] += r['end_length'] < r['record_at_that_time']; a[2] += r['end_length'] == r['record_at_that_time']
        a[3] += max(0, r['record_at_that_time'] - r['end_length']); a[4] += cost(r) / 3600; a[5] += 100 * (r['end_length'] - r['record_at_that_time']) / r['record_at_that_time']
print('key | runs | below record | ties | instr below (sum over runs, double counts) | CPU-h incl. discarded seeds | mean excess %')
for k in sorted(agg, key=str): a = agg[k]; print(k, a[0], a[1], a[2], a[3], '%.1f' % a[4], '%.2f' % (a[5] / a[0]))
# distinct gain: per puzzle, best end vs the lowest record seen
best = {}; rec = {}
for r in R:
    best[r['id']] = min(best.get(r['id'], 999), r['end_length']); rec[r['id']] = min(rec.get(r['id'], 999), r['record_at_that_time'])
print('distinct puzzles', len(best), 'with best run below the lowest listed record:', sum(best[k] < rec[k] for k in best), 'net instr', sum(max(0, rec[k] - best[k]) for k in best))
imp = list(csv.DictReader(open(X + 'experiments/improved_puzzles.csv')))
own = [r for r in imp if float(r['share_of_helpers_in_common_with_public']) < 0.5]; near = [r for r in imp if r not in own]
g = lambda L: sum(int(r['best_public_length']) - int(r['our_length']) for r in L)
print('improved puzzles', len(imp), 'gain', g(imp), '| own construction (<50%% common):', len(own), g(own), '| close to public:', len(near), g(near))
for nm, L in (('own', own), ('near', near)):
    c = collections.Counter(fam[r['id']] for r in L); z = collections.Counter(zone(r['id'], int(r['best_public_length'])) for r in L)
    print(' ', nm, dict(c), dict(z), 'len<150:', sum(int(r['best_public_length']) < 150 for r in L))
# reservoir: how many puzzles sit in each zone in the current store
st = json.load(open('research/round15/jump/data/store_after.json'))
c = collections.defaultdict(lambda: [0, 0])
for k, v in st.items():
    if len(P[k].targets) < 10: key = ('few targets',)
    else: key = (zone(k, v['len']), '<150' if v['len'] < 150 else '150+', fam[k])
    c[key][0] += 1; c[key][1] += v['len']
tried = set(best)
for k in sorted(c): print(k, c[k])
print('tried in production table by zone/len/fam:', collections.Counter((zone(k, rec[k]), '<150' if rec[k] < 150 else '150+', fam[k]) for k in tried))
