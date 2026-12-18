"""Round 1: what predicts a gain; phase accounting; early-stop policy simulation. python3 -I r1fit.py"""
import json, os, collections, statistics as S, random, math
H = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(H, '../data/round1_rows.json')))
def tab(name, key):
    g = collections.defaultdict(list)
    for r in R: g[key(r)].append(r)
    print('--', name)
    for k in sorted(g):
        v = g[k]; cpu = sum(x['cpu'] for x in v); gain = sum(x['gain'] for x in v)
        print('  %-18s n %2d  hits %2d  gain %2d  cpuh %5.1f  gain/h %.3f  per puzzle %.2f  mean best-rec %+.1f  mean cut median-rec %+.1f  mean cut spread %.1f' % (
            k, len(v), sum(x['gain'] > 0 for x in v), gain, cpu, gain / cpu, gain / len(v), S.mean(x['best'] for x in v), S.mean(x['amed'] for x in v), S.mean(x['aspread'] for x in v)))
tab('ipt', lambda r: '3.9-4.35' if r['ipt'] < 4.35 else '4.35-4.6' if r['ipt'] < 4.6 else '4.6-4.8' if r['ipt'] < 4.8 else '4.8-5')
tab('ipt 2 bins', lambda r: '<4.35' if r['ipt'] < 4.35 else '>=4.35')
tab('record length', lambda r: '<125' if r['rec'] < 125 else '125-134' if r['rec'] < 135 else '135-142' if r['rec'] < 143 else '143+')
tab('start lineage', lambda r: r['src'] + (' rule%d' % r['rule']))
tab('start excess', lambda r: '<7%' if r['exc'] < 7 else '7-10%' if r['exc'] < 10 else '10-13%' if r['exc'] < 13 else '13-16%' if r['exc'] < 16 else '16%+')
tab('targets', lambda r: r['nt'])
tab('kernel', lambda r: r['kern'])
tab('cut spread (max-min of 8 seeds at 40%)', lambda r: '0-1' if r['aspread'] <= 1 else '2-6' if r['aspread'] <= 6 else '7-9' if r['aspread'] <= 9 else '10+')
tab('best seed at cut minus record', lambda r: '<=0' if r['amin'] <= 0 else '+1..+2' if r['amin'] <= 2 else '+3..+4' if r['amin'] <= 4 else '+5 and more')
tab('ipt>=4.35 only: lineage', lambda r: 'low ipt' if r['ipt'] < 4.35 else r['src'])
# phase accounting
ga = sum(max(0, -r['amin']) for r in R); gb = sum(r['gain'] for r in R) - ga
T = 3600
print('-- phases: gain already at the 40%% cut %d (A phase %.0f CPU-h), added by the 2 resumed seeds %d (B phase %.0f CPU-h), reheats: %d run, %d improved their input, 0 below record (%.1f CPU-h)' % (
    ga, len(R) * 8 * .4 * T / 3600, gb, len(R) * 2 * .6 * T / 3600, sum(r['reheat'] is not None for r in R),
    sum(r['reheat'] is not None and r['reheat'] - r['rec'] < r['bmin'] for r in R), sum(r['reheat'] is not None for r in R) * 600 / 3600))
dr = [d for r in R for d in r['drops']]
print('   drop of a resumed seed from cut to end: mean %.2f, distribution %s' % (S.mean(dr), sorted(collections.Counter(dr).items())))
d1 = [r['drops'][0] for r in R]; d2 = [r['drops'][1] for r in R]
print('   best-at-cut seed mean drop %.2f, second seed %.2f; winner was the best-at-cut seed in %d of %d (ties count), second in %d' % (
    S.mean(d1), S.mean(d2), sum(r['b'][0] <= r['b'][1] for r in R), len(R), sum(r['b'][1] < r['b'][0] for r in R)))
# seed sd
sds = [S.pstdev(r['a']) for r in R if r['aspread'] > 1]
print('   sd of the 8 cut values (puzzles with spread > 1): median %.2f, mean %.2f' % (S.median(sds), S.mean(sds)))
# policy simulation: seeds in start order = numeric seed order; first batch of 4 = lowest 4 seed ids. a values per seed are not kept
# in order in rows (sorted), so resample: random split of the 8 cut values into 4 + 4, 2000 times.
random.seed(1)
def sim(rule, n=4000):
    """rule(first4 sorted minus rec) -> True = go on with the other 4 seeds and the B phase. Returns (cpu-h, expected gain)."""
    cpu = gain = 0.0
    for r in R:
        a = [x - r['rec'] for x in r['a']]
        for _ in range(n // len(R) + 1):
            f = random.sample(a, 4)
            if rule(sorted(f)): cpu += r['cpu']; gain += r['gain']
            else: cpu += 4 * .4 * T / 3600   # no B phase, no gain counted (conservative: a gain from the first 4 at the cut is dropped)
    return cpu, gain
base = sim(lambda f: True)
print('-- early stop after the first 4 seeds at the cut (random 4 of the 8 observed, gain of stopped puzzles counted as 0)')
for name, rule in [('always continue', lambda f: True), ('stop if best >= +6', lambda f: f[0] < 6), ('stop if best >= +5', lambda f: f[0] < 5), ('stop if best >= +4', lambda f: f[0] < 4),
                   ('stop if best >= +3', lambda f: f[0] < 3), ('stop if all 4 equal (spread 0)', lambda f: f[3] > f[0]),
                   ('stop if spread 0 or best >= +5', lambda f: f[3] > f[0] and f[0] < 5), ('stop if spread 0 or best >= +4', lambda f: f[3] > f[0] and f[0] < 4),
                   ('stop if spread <= 1 or best >= +4', lambda f: f[3] > f[0] + 1 and f[0] < 4)]:
    c, g = sim(rule)
    print('  %-34s cpu share %.2f  gain share %.2f  gain/CPU-h %.3f (x%.2f)' % (name, c / base[0], g / base[1], g / c, (g / c) / (base[1] / base[0])))
# B-phase rule: resume only when the best cut value is <= rec + x
print('-- B phase only if best seed at cut <= record + x (8 seeds as run)')
for x in (0, 1, 2, 3, 4, 99):
    cpu = sum(8 * .4 + (1.2 if r['amin'] <= x else 0) for r in R); g = sum(r['gain'] if r['amin'] <= x else max(0, -r['amin']) for r in R)
    print('  x=%2d: cpu %.0f h, gain %d, %.3f per CPU-h' % (x, cpu, g, g / cpu))
print('-- keep k seeds: cannot be simulated beyond 2 (only 2 were resumed); second seed won %d times, gain owed to the second seed: %d' % (
    sum(r['b'][1] < r['b'][0] for r in R), sum(max(0, min(r['rec'], r['b'][0], r['a'][0]) - r['b'][1]) for r in R)))
