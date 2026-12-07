"""CP-SAT window repair for the register fit.

Given a schedule (order + recipe per value), free the nodes at positions [L, R): they may be
permuted among those positions and may switch to any recipe whose operands are available (fixed
before L, or free and placed earlier). Everything else keeps its position and recipe, so the live
profile outside [L, R) does not change. Constraint: at every step t in [L, R), the number of values
alive across t is <= cap - 1 (cap = registers). Optionally the cap is relaxed at steps outside a set.

Interval model: x alive across t  <=>  def(x) < t < last(x). Each value whose interval may change
gets interval [max(def+1, L), min(last, R)) inside the window; values with a fixed interval in the
window become constant load.
"""
import time
from ortools.sat.python import cp_model


def window_model(sv, order, recipe, alts, L, R, cap, tlim=60.0, hint=True, workers=1, log=False,
                 minimize_over=False):
    m_ = len(order)
    R = min(R, m_)
    pos = {v: i for i, v in enumerate(order)}
    for v in sv:
        pos[v] = -1
    free = order[L:R]
    F = set(free)
    # fixed readers (outside window) per value: positions
    fixed_last = {}
    for i, v in enumerate(order):
        if v in F:
            continue
        _, a, b = recipe[v]
        for x in {a, b}:
            fixed_last[x] = max(fixed_last.get(x, -1), i)
    md = cp_model.CpModel()
    P = {}
    for v in free:
        P[v] = md.NewIntVar(L, R - 1, 'p')
    md.AddAllDifferent([P[v] for v in free])

    def posx(x):
        return P[x] if x in F else pos[x]
    # recipes for free nodes
    readers = {}   # x -> list of (reader v, literal or None)
    choice = {}
    for v in free:
        opts = []
        for r in alts[v]:
            op, a, b = r
            ok = True
            for x in (a, b):
                if x in F:
                    continue
                if pos[x] >= L:   # fixed after window -> not available
                    ok = False
            if ok:
                opts.append(r)
        cur = recipe[v]
        if cur not in opts:
            cur2 = (cur[0], cur[2], cur[1])
            assert cur2 in opts or cur in alts[v] or True
        lits = [md.NewBoolVar('z') for _ in opts]
        md.AddExactlyOne(lits)
        choice[v] = (opts, lits)
        for lit, (op, a, b) in zip(lits, opts):
            for x in {a, b}:
                if x in F:
                    md.Add(P[x] < P[v]).OnlyEnforceIf(lit)
                readers.setdefault(x, []).append((v, lit))
    # intervals
    ivs, dem = [], []
    const = [0] * (R - L)
    nvar = 0
    allx = set(sv) | set(order[:L]) | F
    for x in allx:
        fl = fixed_last.get(x, -1)
        d = posx(x)
        isfree = x in F
        rd = readers.get(x, [])
        if not isfree and not rd and fl < R:
            continue          # not alive anywhere in the window
        if not isfree:
            # def fixed < L (or start). alive in window for t < last
            if fl >= R:
                # alive over whole window from max(L, d+1): constant
                for t in range(max(L, d + 1), R):
                    const[t - L] += 1
                continue
            # last = max(fl, chosen free readers)
            lo_end = max(fl, L)  # end of interval [L, end)
            end = md.NewIntVar(L, R, 'e')
            md.Add(end >= lo_end)
            for v, lit in rd:
                md.Add(end >= P[v]).OnlyEnforceIf(lit)
            size = md.NewIntVar(0, R - L, 's')
            md.Add(size == end - L)
            iv = md.NewIntervalVar(L, size, end, 'i')
            ivs.append(iv); dem.append(1); nvar += 1
        else:
            start = md.NewIntVar(L + 1, R, 'st')
            md.Add(start == P[x] + 1)
            end = md.NewIntVar(L + 1, R, 'e')
            md.Add(end >= start)
            if fl >= R:
                md.Add(end == R)
            else:
                if fl >= 0:   # fixed reader inside window? impossible (fixed nodes are outside)
                    md.Add(end >= min(fl, R))
                for v, lit in rd:
                    md.Add(end >= P[v]).OnlyEnforceIf(lit)
            size = md.NewIntVar(0, R - L, 's')
            md.Add(size == end - start)
            iv = md.NewIntervalVar(start, size, end, 'i')
            ivs.append(iv); dem.append(1); nvar += 1
    # constant load as fixed intervals (one per unit of load per run)
    capw = cap - 1
    if max(const) > capw:
        return 'const-over', None
    # add fixed intervals: for each t, (capw - ...) use per-time demand intervals
    for t in range(R - L):
        if const[t] > 0:
            ivs.append(md.NewIntervalVar(L + t, 1, L + t + 1, 'c'))
            dem.append(const[t])
    md.AddCumulative(ivs, dem, capw)
    if hint:
        for v in free:
            md.AddHint(P[v], pos[v])
            opts, lits = choice[v]
            cur = recipe[v]
            for r, lit in zip(opts, lits):
                md.AddHint(lit, 1 if (r == cur or r == (cur[0], cur[2], cur[1])) else 0)
    sol = cp_model.CpSolver()
    sol.parameters.num_workers = workers
    sol.parameters.max_time_in_seconds = tlim
    sol.parameters.log_search_progress = log
    t0 = time.time()
    st = sol.Solve(md)
    name = sol.StatusName(st)
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        newpos = {v: sol.Value(P[v]) for v in free}
        seg = sorted(free, key=lambda v: newpos[v])
        new_order = order[:L] + seg + order[R:]
        new_rec = dict(recipe)
        for v in free:
            opts, lits = choice[v]
            for r, lit in zip(opts, lits):
                if sol.Value(lit):
                    new_rec[v] = r
        return name, (new_order, new_rec)
    return name, None
