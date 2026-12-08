# screening table on the 6 movers (60 CPU-s per run): recovered per seed, per CPU-h, ratio to stock (fresh seeds 3-5)
import sys
sys.path.insert(0, '/home/user/classy/elf/research/round13/rtune/src')
from summ import runs
arms = [('st', 'stock (production args)', '3,4,5'), ('c3', 'pu0 0.0067 pu1 0.00017 (3x colder)', '3,4'), ('h3', 'pu0 0.06 pu1 0.0015 (3x hotter)', '3,4'),
        ('ce', 'pu1 0.00005 (cold end)', '3'), ('cap1', '--cap 1', '3'), ('cap0', '--cap 0', '3'), ('rb03', '--rb 0.3', '3'), ('rbev4', '--rbev 4 (rebuild every 4 it.)', '3'),
        ('deep1', '--deep 1.0', '3'), ('pfl5', '--pfloor 0.005 (accept agent)', '3,4'), ('big3', '--big 0.3 (large candidates)', '3'),
        ('rbnt', '--rbnt 1 (rebuild never on targets)', '3'), ('cyc2', '--cycles 2 (30-s cycles)', '3,4'), ('cyc4', '--cycles 4 (15-s cycles)', '3'),
        ('spare', 'tw_spare --spare 40 --shrink 0.3', '3'), ('rex', 'tw_rex tasks args (6 replicas)', '3')]
ref = None
print('| arm | change | seeds | recovered per seed | total | runs | per CPU-h | vs stock |')
print('|---|---|---|---|---|---|---|---|')
for a, d, seeds in arms:
    per = []; cpu = 0; n = 0
    for s in seeds.split(','):
        r = runs('%s_s%s' % (a, s)); per.append(sum(v[0] or 0 for v in r.values())); cpu += sum(v[1] for v in r.values()); n += len(r)
    rate = sum(per) / cpu * 3600 if cpu else 0
    if ref is None: ref = rate
    print('| %s | %s | %s | %s | %d | %d | %.0f | %.2f |' % (a, d, seeds, ' / '.join(map(str, per)), sum(per), n, rate, rate / ref))
