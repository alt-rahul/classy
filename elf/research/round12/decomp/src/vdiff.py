# For tuning runs: does the V block (equal-length end state) differ from the window's input set? (by value set)
import sys, glob, os, collections
sys.path.insert(0, '/home/user/classy/elf/research/round12/decomp/src')
import dlib
B = '/home/user/classy/elf/research/round12/decomp/'
pre = sys.argv[1]
res = collections.defaultdict(lambda: [0, 0, 0, []])
for f in sorted(glob.glob(B + 'out/q/' + pre + '*.out')):
    tag = os.path.basename(f)[:-4]; cfg = tag.split('_')[0] + '_' + tag.split('_')[2]; win = tag.split('_', 1)[1]
    sp, prog = dlib.read_pblock(B + 'tmp/sub/' + win + '.txt')
    s0 = {s[3] for s in dlib.steps_of(sp.sv, prog, sp.nreg)}
    bl = dlib.parse_blocks(open(f).read())
    r = res[cfg]; r[0] += 1
    for k, b in bl:
        s1 = {s[3] for s in dlib.steps_of(sp.sv, b, sp.nreg)}
        if s1 != s0: r[1] += 1; r[3].append(round(len(s0 & s1) / len(s0 | s1), 2))
        else: r[2] += 1
for c, r in sorted(res.items()):
    print(c, 'runs', r[0], 'V differs', r[1], 'V same', r[2], 'J of differing', sorted(r[3]))
