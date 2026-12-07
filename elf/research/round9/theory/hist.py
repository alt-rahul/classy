from lib import *
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
rows = {r['id']: r for r in json.load(open('rows.json'))}
snaps = [('20Nov', json.load(open(S+'best_531da57.json'))), ('27Nov', json.load(open(S+'best_667991c.json'))), ('28Nov', json.load(open(S+'best_1d32806.json'))), ('7Dec', load_store())]
def key(r):
    return (r['fam'], 'hard' if r['hard'] else 'med', r['dig'] if r['fam']=='independent' else ('<=14' if r['dig']<=14 else '15-17' if r['dig']<18 else '18'))
A = collections.defaultdict(lambda: [0]*8)
for i, r in rows.items():
    a = A[key(r)]
    for j,(nm,s) in enumerate(snaps): a[j] += s[i]['len']
    a[4] += 1
    a[5] += snaps[3][1][i]['len'] < snaps[2][1][i]['len']
print('%-36s %4s %7s %7s %7s %7s | %7s %7s | %5s' % ('class','puz','20Nov','27Nov','28Nov','7Dec','d27-7', '%','nimp'))
T=[0]*4
for k in sorted(A):
    a = A[k]
    for j in range(4): T[j]+=a[j]
    print('%-36s %4d %7d %7d %7d %7d | %7d %6.2f%% | %5d' % (str(k), a[4], a[0], a[1], a[2], a[3], a[3]-a[2], 100*(a[3]-a[2])/a[2], a[5]))
print(T, T[3]-T[2], 100*(T[3]-T[2])/T[2])
# distribution of per-puzzle gains 28Nov->7Dec
g = collections.Counter(snaps[2][1][i]['len']-snaps[3][1][i]['len'] for i in rows)
print(sorted(g.items()))
# relative gain by puzzle size
