# Team-level view: counts of teams ahead of the public frontier, team-count growth, top-30 trajectories.
import sys, json, datetime as dt
sys.path.insert(0, '/home/user/classy/elf/research/round11/scope')
from lb_load import load
sn = load(sys.argv[1]); L = json.load(open('/home/user/classy/elf/research/round11/scope/lb_lines.json'))
pf = {dt.datetime.fromisoformat(l[0]): l[2] for l in L}
keys = list(sn)
print('teams with a lead over the public proxy of at least X')
print('snapshot      teams  silver_rank  gold_rank |  >=10  >=25  >=50 >=100 >=200 >=500 >=1000 >=1500 >=2000')
for t in keys[::12] + [keys[-1]]:
    sc = [r[0] for r in sn[t]]; p = pf[t]; n = len(sc)
    print(t.strftime('%m-%d %H:%M'), '%6d %8d %8d   |' % (n, int(0.05 * n), 10 + int(0.002 * n)), ' '.join('%5d' % sum(1 for s in sc if p - s >= x) for x in (10, 25, 50, 100, 200, 500, 1000, 1500, 2000)))
last = keys[-1]
def score_at(tid, t):
    for r in sn[t]:
        if r[1] == tid: return r[0]
    return None
def near(days):
    tgt = last - dt.timedelta(days=days)
    return min(keys, key=lambda k: abs((k - tgt).total_seconds()))
k1, k3, k7 = near(1), near(3), near(7)
print('\ntop 30 at', last, ' (score, subs, change over 1 d / 3 d / 7 d, last submission)')
for i, r in enumerate(sn[last][:30]):
    s, tid, nm, n, ls = r
    ch = []
    for k in (k1, k3, k7):
        o = score_at(tid, k); ch.append('  new' if o is None else '%5d' % (s - o))
    print('%2d %-28s %7d %5d  %s  %s' % (i + 1, nm[:28], s, n, ' '.join(ch), ls[:16]))
# who was top 30 seven days ago and is not now; entry scores of new top-30 teams
old = {r[1] for r in sn[k7][:30]}; new = {r[1] for r in sn[last][:30]}
print('\ntop-30 turnover in 7 days:', len(new - old), 'new teams')
# first-appearance scores relative to public frontier, for teams now in top 50
first = {}
for t in keys:
    for j, r in enumerate(sn[t]):
        if r[1] not in first: first[r[1]] = (t, r[0], pf[t], r[3])
print('\nteams now in the top 50 whose FIRST visible score was already >= 300 below the public proxy (first snapshot 24 Nov excluded)')
for i, r in enumerate(sn[last][:50]):
    t, s, p, n = first[r[1]]
    if t != keys[0] and p - s >= 300: print('%2d %-26s first %s %d (public %d, lead %d, subs then %d) now %d subs %d' % (i + 1, r[2][:26], t.strftime('%m-%d %H:%M'), s, p, p - s, n, r[0], r[3]))
