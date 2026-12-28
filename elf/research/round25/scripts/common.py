"""Shared loader for the round 25 analyses (reads research/round25/passes.json built by build_table.py)."""
import json, os, math, collections
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R24_T = 1798373820   # 27 Dec 12:17 UTC: the last harvest in the round 24 data

def src_of(tag):
    if not tag: return 'unknown'
    if tag.startswith('kg:') or tag.startswith('peer:'): return 'own'
    if 'goodpjw2008' in tag: return 'goodpjw'
    return 'pub'

def load():
    rows = json.load(open(HERE + '/passes.json'))
    rows.sort(key=lambda r: r['t_launch'])
    hist = collections.defaultdict(list)   # (puzzle, record) -> earlier passes
    hp = collections.defaultdict(list)     # puzzle -> earlier long passes
    for r in rows:
        r['gap'] = r['T'] == 3600 and r['seeds'] == 8 and abs(r['cut'] - 0.4) < 1e-9 and r['keep'] == 2
        st = [s for s in (r['starts'] or []) if s]
        r['gapstart'] = bool(st) and min(st) == r['record']
        r['age_h'] = None if r['rec_t'] is None else (r['t_launch'] - r['rec_t']) / 3600.0
        r['src'] = src_of(r['rec_tag'])
        a = r['a']; r['cutgap'] = (min(a) - r['record']) if a else None
        r['endgap'] = (r['best'] - r['record']) if r['best'] is not None else None
        r['win'] = r['endgap'] is not None and r['endgap'] < 0
        r['kgain'] = -r['endgap'] if r['win'] else 0
        key = (r['k'], r['record'])
        r['prev_same'] = [p for p in hist[key] if p['T'] >= 1200]
        r['prev_puz'] = [p for p in hp[r['k']] if p['T'] >= 1200]
        hist[key].append(r); hp[r['k']].append(r)
        r['new'] = r['t_launch'] > R24_T
    return rows

def pois_ci(n, lo=0.05, hi=0.95):
    """exact (gamma) Poisson interval for a count"""
    from math import exp, log
    def cdf(k, m):
        s = 0.0; t = exp(-m)
        for i in range(k + 1):
            s += t; t *= m / (i + 1)
        return s
    def solve(f):
        a, b = 0.0, max(10.0, 5.0 * n + 20)
        for _ in range(80):
            m = (a + b) / 2
            if f(m): a = m
            else: b = m
        return (a + b) / 2
    L = 0.0 if n == 0 else solve(lambda m: 1 - cdf(n - 1, m) < lo)
    U = solve(lambda m: cdf(n, m) > 1 - hi)
    return L, U

def line(name, rs):
    n = len(rs); w = sum(r['win'] for r in rs); kg = sum(r['kgain'] for r in rs); mg = sum(r['merged'] for r in rs)
    cpu = sum(r['cpu_h'] for r in rs)
    L, U = pois_ci(w)
    gpw = (kg / w) if w else 1.5
    return '%-52s n %4d wins %3d kgain %3d merged %3d cpu %7.1f | kgain/h %.4f merged/h %.4f | wins/h 90%% CI %.4f-%.4f (x%.2f inst/win)' % (
        name, n, w, kg, mg, cpu, kg / cpu if cpu else 0, mg / cpu if cpu else 0, L / cpu if cpu else 0, U / cpu if cpu else 0, gpw)
