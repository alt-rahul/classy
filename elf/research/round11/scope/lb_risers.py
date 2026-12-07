# Trajectories of teams that went from near the public frontier to >= 600 below it (how fast, how steady).
import sys, json, datetime as dt
sys.path.insert(0, '/home/user/classy/elf/research/round11/scope')
from lb_load import load
sn = load(sys.argv[1]); L = json.load(open('/home/user/classy/elf/research/round11/scope/lb_lines.json'))
pf = {dt.datetime.fromisoformat(l[0]): l[2] for l in L}
keys = list(sn); traj = {}
for t in keys:
    for s, tid, nm, n, ls in sn[t]:
        traj.setdefault(tid, []).append((t, s, pf[t] - s, n, nm))
last = keys[-1]; out = []
for tid, tr in traj.items():
    if tr[-1][0] != last or tr[-1][2] < 600: continue
    # last time the team was within 150 of the public proxy (or behind it)
    near = [i for i, x in enumerate(tr) if x[2] <= 150]
    if not near: continue
    i0 = near[-1]; days = (last - tr[i0][0]).total_seconds() / 86400
    out.append((tr[-1][1], tr[-1][4], tr[i0][0], tr[i0][1], days, tr[-1][2], tr[-1][3] - tr[i0][3], tid))
out.sort()
print('teams now >= 600 ahead of the public proxy that were within 150 of it (or behind) at some snapshot since 24 Nov')
print('%-26s %7s  %-11s %7s %5s %6s %5s %8s' % ('team', 'now', 'left public', 'then', 'days', 'lead', 'subs', 'lead/day'))
for s, nm, t0, s0, d, lead, ds, tid in out:
    print('%-26s %7d  %-11s %7d %5.1f %6d %5d %8.0f' % (nm[:26], s, t0.strftime('%m-%d %H:%M'), s0, d, lead, ds, lead / max(d, 0.1)))
print(len(out), 'such teams;', sum(1 for tid, tr in traj.items() if tr[-1][0] == last and tr[-1][2] >= 600), 'teams >= 600 ahead in total')
for want in sys.argv[2:]:
    for tid, tr in traj.items():
        if tr[-1][4].startswith(want):
            print('\n' + tr[-1][4], '(lead over public proxy by snapshot; only changes shown)')
            prev = None
            for t, s, ld, n, nm in tr:
                if s != prev: print('  %s %7d lead %5d subs %d' % (t.strftime('%m-%d %H:%M'), s, ld, n)); prev = s
