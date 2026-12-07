# Public-frontier proxy from the leaderboard: the lowest score shared by >= 8 teams whose last submission is < 30 h old.
import sys, collections, datetime as dt, json
sys.path.insert(0, '/home/user/classy/elf/research/round11/scope')
from lb_load import load
sn = load(sys.argv[1])
out = []
for t, rows in sn.items():
    c = collections.Counter()
    for s, tid, nm, n, last in rows:
        try: ls = dt.datetime.strptime(last[:19], '%Y-%m-%d %H:%M:%S')
        except ValueError: continue
        if (t - ls).total_seconds() < 30 * 3600: c[int(s)] += 1
    cand = sorted(s for s, k in c.items() if k >= 8)
    pf = cand[0] if cand else None
    sc = [r[0] for r in rows]; n = len(sc)
    out.append((t.isoformat(), n, pf, [int(sc[i - 1]) for i in (1, 2, 3, 5, 10, 15, 20, 30, 50, 100, 200)], int(sc[int(0.05 * n) - 1]), int(sc[int(0.10 * n) - 1]), int(sc[10 + int(0.002 * n) - 1])))
json.dump(out, open('lb_lines.json', 'w'))
for o in out[::6] + [out[-1]]:
    print(o[0][5:16], o[1], 'pub~', o[2], o[3], 'silver', o[4], 'bronze', o[5], 'gold', o[6])
