# Gap statistics (public proxy - line), team growth, public velocity. Run: python3 -I lb_gap.py
import json, datetime as dt, statistics as st
L = json.load(open('/home/user/classy/elf/research/round11/scope/lb_lines.json'))
T = [dt.datetime.fromisoformat(l[0]) for l in L]
idx = {'#1': 0, '#5': 3, '#10': 4, '#15': 5, '#20': 6, '#30': 7, '#50': 8, '#100': 9, '#200': 10}
def gaps(nm, since):
    return [l[2] - l[3][idx[nm]] for l, t in zip(L, T) if t >= since]
for since in (dt.datetime(2026, 11, 24), dt.datetime(2026, 12, 1, 4)):
    print('gap to the public proxy since', since.strftime('%d %b'), '(min / median / max / now)')
    for nm in idx:
        g = gaps(nm, since); print('  %-5s %5d %5d %5d %5d' % (nm, min(g), st.median(g), max(g), g[-1]))
def at(when): return min(range(len(T)), key=lambda i: abs((T[i] - when).total_seconds()))
now = T[-1]
for d in (1, 2, 4, 6.9):
    i = at(now - dt.timedelta(days=d))
    print('public proxy over the last %.1f d: %+.0f per day; teams %+.0f per day; #10 %+.0f; #30 %+.0f' % (d, (L[-1][2] - L[i][2]) / d, (L[-1][1] - L[i][1]) / d, (L[-1][3][4] - L[i][3][4]) / d, (L[-1][3][7] - L[i][3][7]) / d))
n0 = L[-1][1]; left = (dt.datetime(2027, 1, 21, 23, 59) - now).total_seconds() / 86400
for rate in (60, 100, 150):
    n = n0 + rate * left
    print('entries close in %.1f d; at %d new teams/day: %d teams, gold rank %d, silver rank %d, bronze rank %d' % (left, rate, n, 10 + int(0.002 * n), int(0.05 * n), int(0.10 * n)))
