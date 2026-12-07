# retention table and scenario checks on top of model.py (imports its functions; re-runs its base table once)
import io, contextlib, random
with contextlib.redirect_stdout(io.StringIO()):
    import model as M
ps = M.ps; q = M.q
print('retention to the deadline of a gain made on day d (mean over draws; day 0 = 7 Dec, day 52 = 28 Jan)')
print('%-28s' % 'gain' + ''.join('%8s' % ('d=%d' % d) for d in (0, 14, 28, 38, 45, 50)))
for lab, c, f in (('pure, converged/lineage', 'pure', False), ('pure, fresh public version', 'pure', True), ('random-like, converged', 'rand', False), ('random-like, fresh', 'rand', True)):
    print('%-28s' % lab + ''.join('%8.2f' % (sum(M.retention(p, c, d, f) for p in ps) / len(ps)) for d in (0, 14, 28, 38, 45, 50)))
print('\ndurable yield per CPU-h for the next CPU-hour today (gross now x retention from day 0), median and 10-90% range')
def rng_(v): return '%.3f (%.3f-%.3f)' % (q(v, .5), q(v, .1), q(v, .9))
rows = [('pure converged, first pass', [p['y_pure'] * p['age'] * M.retention(p, 'pure', 0) for p in ps]),
        ('pure, fresh version (0.4 CPU-h per pass)', [p['q_pure'] / 0.4 * M.retention(p, 'pure', 0, True) for p in ps]),
        ('random-like converged', [p['y_rand'] * p['age'] * M.retention(p, 'rand', 0) for p in ps]),
        ('random-like, fresh version', [p['q_rand'] / 0.4 * M.retention(p, 'rand', 0, True) for p in ps]),
        ('random-like converged, made on day 45', [p['y_rand'] * p['age'] * M.retention(p, 'rand', 45) for p in ps]),
        ('random-like fresh, made on day 45', [p['q_rand'] / 0.4 * M.retention(p, 'rand', 45, True) for p in ps])]
for lab, v in rows: print('  %-42s %s' % (lab, rng_(v)))
print('\nscenario checks: lead p50 (p10-p90) under (a) current and (b) proposed')
def scen(lab, f):
    out = []
    for name, pol in (('a', M.CUR), ('b', M.NEW)):
        L = []
        for p in ps:
            p2 = dict(p); f(p2); L.append(M.run(p2, pol)[0])
        out.append('%s %4.0f (%3.0f-%3.0f)' % (name, q(L, .5), q(L, .1), q(L, .9)))
    print('  %-58s %s' % (lab, '   '.join(out)))
scen('base', lambda p: None)
scen('slow decay (alpha 0.4), no pure cap', lambda p: p.update(alpha=0.4, cap_pure=1e9))
scen('no decay at all (alpha -> 0.01), no cap  [the "0.13/CPU-h" plan]', lambda p: p.update(alpha=0.01, cap_pure=1e9))
scen('today as soft as 28 Nov (age 1)', lambda p: p.update(age=1.0))
scen('today much harder (age 0.2)', lambda p: p.update(age=0.2))
scen('random-like yield 5x measured', lambda p: p.update(y_rand=p['y_rand'] * 5, q_rand=p['q_rand'] * 5))
scen('random-like yield 5x and no release', lambda p: p.update(y_rand=p['y_rand'] * 5, q_rand=p['q_rand'] * 5, dumps=[]))
scen('1 TPU session per week', lambda p: p.update(tpu_sessions=1))
scen('10 TPU sessions per week', lambda p: p.update(tpu_sessions=10))
