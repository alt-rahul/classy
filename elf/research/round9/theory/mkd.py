import sys
pid = sys.argv[1]; hdr = open('inR_%s.txt' % pid).readline().split()
base = set()
L = open('dr_%s.out' % pid).read().split('\n'); k = 0; out = []
while k < len(L):
    f = L[k].split()
    if f and f[0] == 'D':
        n = int(f[3]); h = hdr[:-1] + [str(n)]
        out.append(' '.join(h) + '\n' + '\n'.join(L[k+1:k+1+n]) + '\n'); k += n + 1
    else: k += 1
open('drin_%s.txt' % pid, 'w').write(''.join(out)); print(len(out))
