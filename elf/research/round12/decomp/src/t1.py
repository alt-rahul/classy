# functional test: one window sub-problem, engine run, decode, splice, schedule, validate
import sys, random, time
sys.path.insert(0, '/home/user/classy/elf/research/round12/decomp/src')
import dlib
pid, k, secs, seed = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
p, prog = dlib.read_pblock('/home/user/classy/elf/research/round12/bigctl/in/%s.txt' % pid)
P = dlib.Prog(p, prog)
rng = random.Random(seed)
W = rng.sample(P.Tc, k)
txt, info = P.sub_pblock(W)
print('n', P.n, '|F|', len(info['F']), '|X|', len(info['X']), 'starts', info['k'], 'targets', len(info['targets']))
m = dlib.CpuMeter()
out, err = dlib.run_engine(txt, secs, seed)
print('engine cpu %.1f' % m.children()); print(err.strip()[-600:])
bl = dlib.parse_blocks(out)
print('blocks', [(b[0], len(b[1])) for b in bl])
for kind, sp in bl:
    st = dlib.steps_of(info['starts'], sp, info['nregs'])
    print(kind, 'new window values', len(st))
    order = dlib.splice_order(P, st, info['F'])
    t0 = time.time()
    np_ = dlib.schedule_set(p, order, seed=seed)
    print('sched', 'None' if np_ is None else len(np_), '%.2fs' % (time.time() - t0))
    if np_: print('validate', dlib.check(p, np_))
