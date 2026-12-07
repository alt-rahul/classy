# leaderboard lines relative to the public frontier, per day (leaderboard history dataset, CC0)
import zipfile, csv, io, json, math, sys
from lib import W
Z = zipfile.ZipFile(W + '/../scout9/ds/lbhist/d.zip')
names = sorted(n for n in Z.namelist() if n.startswith('snapshots/'))
# public frontier at end of day: asteriospanoras daily_frontier.csv to 4 Dec, notebook titles after (SCOUT A3), store on 7 Dec
F = {r['day']: int(r['best_public_score_end_of_day']) for r in csv.DictReader(open(W + '/ast/daily_frontier.csv'))}
F.update({'2026-12-05': 125178, '2026-12-06': 125110, '2026-12-07': 125080})
byday = {}
for n in names:
    day = n.split('publicleaderboard-')[1][:10]; hh = n.split('T')[1][:2]
    byday.setdefault(day, []).append(n)
out = []
print('%-10s %6s %5s | %7s %7s %7s %7s %7s | lead over public needed for: %5s %5s %6s %6s | teams below public by >0 / >=10 / >=50 / >=100 / >=300 / >=1000' % (
    'day', 'public', 'teams', '#1', '#10', 'gold', 'silver', 'bronze', '#10', 'gold', 'silver', 'bronze'))
for day in sorted(byday):
    n = byday[day][-1] if day != '2026-12-07' else byday[day][-1]
    rows = list(csv.DictReader(io.TextIOWrapper(Z.open(n), 'utf-8-sig')))
    sc = sorted(float(r['Score']) for r in rows)
    N = len(sc)
    # the frontier of the previous end of day is what teams could have submitted by the snapshot (22:00 UTC)
    f = F.get(day)
    if f is None: continue
    g = 10 + math.ceil(0.002 * N); s = math.ceil(0.05 * N); b = math.ceil(0.10 * N)
    cnt = [sum(x < f - d for x in sc) for d in (0, 9.5, 49.5, 99.5, 299.5, 999.5)]
    out.append(dict(day=day, f=f, N=N, r1=sc[0], r10=sc[9], gold=sc[g - 1], silver=sc[s - 1], bronze=sc[b - 1], cnt=cnt, at=sum(abs(x - f) < 0.5 for x in sc)))
    print('%-10s %6d %5d | %7d %7d %7d %7d %7d | %32d %5d %6d %6d | %s  (at frontier exactly: %d)' % (
        day[5:], f, N, sc[0], sc[9], sc[g - 1], sc[s - 1], sc[b - 1], f - sc[9], f - sc[g - 1], f - sc[s - 1], f - sc[b - 1], cnt, out[-1]['at']))
json.dump(out, open('lb_lines.json', 'w'))
# distribution of leads on the last day
rows = list(csv.DictReader(io.TextIOWrapper(Z.open(names[-1]), 'utf-8-sig')))
sc = sorted(float(r['Score']) for r in rows); f = 125080
print('\n7 Dec 02:00: rank of a team holding a lead d over the public frontier (strictly better scores ahead; ties by time):')
for d in (0, 5, 10, 20, 50, 100, 150, 200, 300, 500, 750, 1000, 1500, 2000):
    print('  lead %5d -> score %6d rank %4d (top %.1f%%)' % (d, f - d, 1 + sum(x < f - d for x in sc), 100 * (1 + sum(x < f - d for x in sc)) / len(sc)))
