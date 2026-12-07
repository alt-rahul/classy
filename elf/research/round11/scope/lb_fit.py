# Fits rank lines and projects them to the deadline (2027-01-28 23:59 UTC). Run: python3 -I lb_fit.py
import json, math, datetime as dt
L = json.load(open('/home/user/classy/elf/research/round11/scope/lb_lines.json'))
T0 = dt.datetime(2026, 11, 18)            # competition start
END = dt.datetime(2027, 1, 28, 23, 59)
names = ['#1', '#2', '#3', '#5', '#10', '#15', '#20', '#30', '#50', '#100', '#200']
ser = {n: [] for n in names + ['public', 'silver5%', 'bronze10%', 'gold']}
ts = []
for t, n, pf, lines, sil, bro, gold in L:
    d = (dt.datetime.fromisoformat(t) - T0).total_seconds() / 86400
    ts.append(d)
    for nm, v in zip(names, lines): ser[nm].append(v)
    ser['public'].append(pf); ser['silver5%'].append(sil); ser['bronze10%'].append(bro); ser['gold'].append(gold)
dend = (END - T0).total_seconds() / 86400
def lsq(xs, ys):
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b
def proj(nm, since):
    xs = [x for x in ts if x >= since]; ys = ser[nm][-len(xs):]
    a, b = lsq(xs, ys)                                   # linear
    lin = a + b * dend
    a2, b2 = lsq([math.log(x) for x in xs], ys)          # y = a + b ln(age): rate ~ 1/age
    lg = a2 + b2 * math.log(dend)
    # power-law improvement: y = y_now - c * ((age/age_now)^p - 1), p = 0.24 (yield ~ CPU^-0.76), c from current slope
    p = 0.24; now = xs[-1]; c = -b * now / p
    pw = ys[-1] - c * ((dend / now) ** p - 1)
    return b, lin, lg, pw
print('now: day %.2f, deadline day %.2f, %.1f days left' % (ts[-1], dend, dend - ts[-1]))
for since, lab in ((12.5, 'fit from 30 Nov 12:00 (after the release)'), (15.75, 'fit from 3 Dec 18:00 (last ~4 days)')):
    print('\n' + lab)
    print('%-10s %8s %9s | %9s %9s %9s | lead over public needed (lin / log / pow)' % ('line', 'now', 'per day', 'linear', 'log-age', 'pow 0.24'))
    P = proj('public', since)
    for nm in ['public', '#1', '#3', '#5', '#10', '#15', 'gold', '#20', '#30', '#50', '#100', '#200', 'silver5%', 'bronze10%']:
        b, lin, lg, pw = proj(nm, since)
        print('%-10s %8d %9.1f | %9.0f %9.0f %9.0f | %6.0f %6.0f %6.0f' % (nm, ser[nm][-1], b, lin, lg, pw, P[1] - lin, P[2] - lg, P[3] - pw))
print('\ngap to public over time (public - line)')
for i in range(0, len(ts), 12):
    print(L[i][0][5:13], ' '.join('%s %5d' % (nm, ser['public'][i] - ser[nm][i]) for nm in ['#1', '#5', '#10', 'gold', '#20', '#30', '#50', '#100']))
i = len(ts) - 1
print(L[i][0][5:13], ' '.join('%s %5d' % (nm, ser['public'][i] - ser[nm][i]) for nm in ['#1', '#5', '#10', 'gold', '#20', '#30', '#50', '#100']))
