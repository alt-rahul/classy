"""Build data/controls.json: single-target rebuild positive controls.
class A: the old program is a real store program; the rebuild of one target, taken from the later (shorter) public
         program, already saves >= 1 instruction when transplanted alone.
class B: hybrid: the new public program N with one target's derivation put back to the OLD program's recipe (a valid,
         longer program); the single-target rebuild that turns it into N is the control."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/home/user/classy/elf/src')
from dag import *
from sched import schedule
from validate import run as vrun
P = load_puzzles()
B = ROOT + '/research/round19/moves/'
A = json.load(open(B + 'runs/attrib.json'))
def step(D, Dn, t, tset, S):
    r = rebuild_step(D, Dn, t, tset, S)
    if r is None: return None
    D2, new, rem, pool, k = r
    removed = [v for v in D if v not in D2 or D2[v] != D[v]]
    return D2, new, removed, pool
def live_point(prog, sv, leaves, nreg=48):
    """do all leaves sit in registers at one point of the program? returns (bool, max number simultaneously held)"""
    reg = [None] * nreg
    for i, v in enumerate(sv): reg[i] = v
    # last read index of each register content
    n = len(prog); vals = []; regs_at = []
    cur = list(reg)
    for op, i, j, d in prog:
        a, b = cur[i], cur[j]
        r = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        cur[d] = r; regs_at.append(set(x for x in cur if x is not None))
    best = max([len(leaves & s) for s in regs_at] + [len(leaves & set(sv))])
    return best == len(leaves), best
def make(e, cls, Dold, oprog_base, Dn, ti, p, S, tset, events_meta):
    t = p['targets'][ti]
    r = step(Dold, Dn, t, tset, S)
    if r is None: return None
    D2, new, removed, pool = r
    gain = len(Dold) - len(D2)
    if gain < 1: return None
    leaves = {x for d in new.values() for x in d[1:] if x not in new}
    return dict(D2=D2, new=new, removed=removed, pool=pool, gain=gain, leaves=leaves, t=t)
out = []; seen = set()
stats = dict(A=0, B=0, A_nosched=0, B_nosched=0)
only = sys.argv[1] if len(sys.argv) > 1 else 'AB'
for line in open(B + 'runs/events_old.jsonl'):
    e = json.loads(line); p = P[e['pid']]; S = set(p['sv']); tset = set(p['targets']) - S
    oprog, nprog = e['old']['prog'], e['new']['prog']
    Do, oo = defs_of(oprog, p['sv']); Dn, on = defs_of(nprog, p['sv'])
    if len(Do) != len(oprog) or len(Dn) != len(nprog): continue
    Do = gc(Do, tset, S); Dn = gc(Dn, tset, S)
    if len(Do) != len(oprog) or len(Dn) != len(nprog): continue
    cands = []
    if 'A' in only:
        for ti, t in enumerate(p['targets']):
            if t in S: continue
            m = make(e, 'A', Do, oprog, Dn, ti, p, S, tset, None)
            if m: cands.append(('A', ti, Do, oprog, oo, m))
    if 'B' in only:
        for ti, t in enumerate(p['targets']):
            if t in S: continue
            r = step(Dn, Do, t, tset, S)          # put the old recipe of t back into N
            if r is None: continue
            Dh = r[0]
            if len(Dh) <= len(Dn) or len(Dh) > len(Dn) + 3: continue
            m = make(e, 'B', Dh, None, Dn, ti, p, S, tset, None)
            if not m or m['D2'] != Dn: continue
            hprog = schedule(Dh, on, p['sv'], p['nreg'], iters=3000)
            if hprog is None or vrun(p['sv'], p['targets'], p['limit'], hprog, p['nreg']): stats['B_nosched'] += 1; continue
            _, ho = defs_of(hprog, p['sv'])
            cands.append(('B', ti, Dh, hprog, ho, m))
    for cls, ti, Dold, oldprog, oldorder, m in cands:
        depth = len(m['new'])
        key = (e['pid'], ti, cls, depth, len(oldprog))
        if key in seen: continue
        seen.add(key)
        if cls == 'A':
            newprog = schedule(m['D2'], oldorder, p['sv'], p['nreg'], iters=20000)
            if newprog is not None and vrun(p['sv'], p['targets'], p['limit'], newprog, p['nreg']): newprog = None
            if newprog is None: stats['A_nosched'] += 1
        else:
            newprog = nprog
        lp, lmax = live_point(oldprog, p['sv'], m['leaves'] - set())
        # topological order of the witness
        w = []; done = set()
        def put(v):
            if v in done or v not in m['new']: return
            for x in m['new'][v][1:]: put(x)
            done.add(v); w.append([m['new'][v][0], m['new'][v][1], m['new'][v][2], v])
        put(m['t'])
        for v in m['new']: put(v)
        memo = {}
        def h(v):
            if v not in m['new']: return 0
            if v not in memo: memo[v] = 1 + max(h(x) for x in m['new'][v][1:])
            return memo[v]
        out.append(dict(
            puzzle=e['pid'], cls=cls, target_index=ti, target=m['t'], target_bits=m['t'].bit_length(),
            depth=depth, removed=len(m['removed']), gain=m['gain'], height=h(m['t']),
            shape=shape(m['new'], m['t']), old_len=len(oldprog), new_len=len(oldprog) - m['gain'],
            pool='all values of the old program except the removed ones and those that depend on the target',
            pool_size=m['pool'], n_leaves=len(m['leaves']), leaves=sorted(m['leaves']),
            leaves_in_registers_at_one_point=lp, max_leaves_at_one_point=lmax,
            removed_values=sorted(m['removed']), witness=w,
            old_prog=oldprog, new_prog=newprog, new_prog_kind=('spliced' if cls == 'A' else 'store') if newprog else None,
            event=dict(commit=e['commit'], date=e['date'], old_tag=e['old']['tag'], new_tag=e['new']['tag'],
                       origin=A.get('%s|%d' % (e['pid'], e['new']['len'])), store_old_len=e['old']['len'], store_new_len=e['new']['len'])))
        stats[cls] += 1
print(stats, file=sys.stderr)
json.dump(out, open(sys.argv[2] if len(sys.argv) > 2 else B + 'data/controls.json', 'w'), separators=(',', ':'))
