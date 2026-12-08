# mq.py NAME=GLOB ...: per quarter and excess (-1..6): time, proposals, downs, swap ups, rebuild ups (per CPU-s), from M lines
import sys, glob, collections
H = '/home/user/classy/elf/research/round13/rtune/out/'
for arg in sys.argv[1:]:
    name, pat = arg.split('='); A = collections.defaultdict(lambda: [0.0] * 5); n = 0
    for f in glob.glob(H + pat):
        got = False
        for l in open(f):
            if l.startswith('M '):
                t = l.split(); got = True
                for i in range(5): A[(int(t[2]), int(t[3]))][i] += float(t[4 + i])
        n += got
    print('== %s (%d runs): per quarter, excess: time%% | down/s swapUp/s rbUp/s' % (name, n))
    for q in range(4):
        tq = sum(A[(q, b)][0] for b in range(-1, 7)) or 1
        print('  Q%d ' % q + '  '.join('%d:%2.0f%% %4.0f/%4.0f/%3.0f' % (b, 100 * A[(q, b)][0] / tq, A[(q, b)][2] / max(A[(q, b)][0], 1e-9), A[(q, b)][3] / max(A[(q, b)][0], 1e-9), A[(q, b)][4] / max(A[(q, b)][0], 1e-9)) for b in range(0, 5)))
