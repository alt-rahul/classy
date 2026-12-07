# Splice test: for every differing V block (and R block) of a tuning run, splice into the full program, schedule into 48
# registers (bin/sched: schedule() + strongSchedule), validate. Reports fit rate and scheduler CPU.
import sys, glob, os, json, time, re
sys.path.insert(0, '/home/user/classy/elf/research/round12/decomp/src')
import dlib
B = '/home/user/classy/elf/research/round12/decomp/'
pre = sys.argv[1]
meta = json.load(open(B + 'tmp/sub/meta.json'))
cache = {}
ok = fail = 0; m = dlib.CpuMeter(); rows = []
for f in sorted(glob.glob(B + 'out/q/' + pre + '*.out')):
    tag = os.path.basename(f)[:-4]; win = tag.split('_', 1)[1]; pid = meta[win]['pid']
    if pid not in cache:
        p, prog = dlib.read_pblock(B + '../bigctl/in/%s.txt' % pid); cache[pid] = (p, dlib.Prog(p, prog))
    p, P = cache[pid]
    sp, sprog = dlib.read_pblock(B + 'tmp/sub/' + win + '.txt')
    s0 = {s[3] for s in dlib.steps_of(sp.sv, sprog, sp.nreg)}
    for k, b in dlib.parse_blocks(open(f).read()):
        st = dlib.steps_of(sp.sv, b, sp.nreg)
        if {s[3] for s in st} == s0: continue
        F = set(sp.sv) - set(p.sv)
        order = dlib.splice_order(P, st, F)
        c0 = m.children(); np_ = dlib.schedule_set(p, order, seed=1); dc = m.children() - c0
        how = 'alap'
        if np_ is None:
            order2 = [v for v in P.order if v in F] + [s[3] for s in st]
            np_ = dlib.schedule_set(p, order2, seed=2); how = 'append'
        e = dlib.check(p, np_) if np_ else 'nofit'
        rows.append((tag, k, len(F) + len(st), None if np_ is None else len(np_), e, how, round(dc, 2)))
        if np_ and not e: ok += 1
        else: fail += 1
for r in rows: print(*r)
print('fit+valid', ok, 'fail', fail, 'sched cpu %.1f' % m.children())
