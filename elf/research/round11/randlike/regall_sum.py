import pickle, collections
R = pickle.load(open('regall.pkl', 'rb'))
print('random-like puzzles', len(R))
def b(x): return '<=44' if x <= 44 else '45-46' if x <= 46 else '47' if x == 47 else '48 (tight)'
for nm, key in (('by register need of the 28 Nov program (fit48, 2 s)', 'fo'), ('by register need of the current program', 'fn')):
    c = collections.defaultdict(lambda: [0, 0, 0, 0])
    for r in R: k = b(r[key]); c[k][0] += 1; c[k][1] += r['lo'] > r['ln']; c[k][2] += r['lo'] - r['ln']; c[k][3] += r['lo']
    print(nm)
    for k in sorted(c): print('   %-11s puzzles %3d  improved %3d (%.0f%%)  gain %4d  = %.2f%% of 28 Nov length (mean len %.0f)' % (k, c[k][0], c[k][1], 100 * c[k][1] / c[k][0], c[k][2], 100 * c[k][2] / c[k][3], c[k][3] / c[k][0]))
# control for length: puzzles with 28 Nov length >= 220
for lo_, hi_ in ((0, 180), (180, 220), (220, 999)):
    s = [r for r in R if lo_ <= r['lo'] < hi_]; t = [r for r in s if r['fo'] >= 48]; u = [r for r in s if r['fo'] < 47]
    f = lambda x: (len(x), 100 * sum(r['lo'] - r['ln'] for r in x) / max(1, sum(r['lo'] for r in x)))
    print('len %d-%d: tight n %d gain %.2f%% | slack>=2 n %d gain %.2f%%' % (lo_, hi_, *f(t), *f(u)))
print('transitions old->new need:', sorted(collections.Counter((b(r['fo']), b(r['fn'])) for r in R if r['lo'] > r['ln']).items()))
