# Chained runs (production-like: each run starts from the previous run's best program).
# usage (from runq): chain.py --cpu --time T --seed S --n K --bin BIN [engine args]  < input
# runs BIN K times for T CPU-s each (seeds S*1000+i), feeds the R block of run i as the input of run i+1,
# stderr = all runs' stderr + a final "CHAIN id start0 -> best" line; stdout = the final R block (if any).
import sys, subprocess
a = sys.argv[1:]; T = a[a.index('--time') + 1]; S = int(a[a.index('--seed') + 1]); K = int(a[a.index('--n') + 1]); BIN = a[a.index('--bin') + 1]
rest = []; i = 0
while i < len(a):
    if a[i] in ('--time', '--seed', '--n', '--bin'): i += 2; continue
    if a[i] == '--cpu': i += 1; continue
    rest.append(a[i]); i += 1
inp = sys.stdin.read(); hdr = inp.split('\n')[0].split(); pid = hdr[1]; start0 = int(hdr[-1]); cur = inp; best = start0; lastR = ''
B = '/home/user/classy/elf/research/round12/bigctl/'
for r in range(K):
    p = subprocess.run([B + BIN, '--cpu', '--time', T, '--seed', str(S * 1000 + r)] + rest, input=cur, capture_output=True, text=True)
    sys.stderr.write('# run %d\n' % r + p.stderr); sys.stderr.flush()
    L = p.stdout.split('\n')
    for k, l in enumerate(L):
        t = l.split()
        if t and t[0] == 'R':
            n = int(t[3]); prog = L[k + 1:k + 1 + n]
            if n < best:
                best = n; lastR = '\n'.join(L[k:k + 1 + n]) + '\n'
                cur = ' '.join(hdr[:-1] + [str(n)]) + '\n' + '\n'.join(prog) + '\n'
            break
sys.stdout.write(lastR)
sys.stderr.write('CHAIN %s %d -> %d\n' % (pid, start0, best))
