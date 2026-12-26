"""Characterise the shared layer of random-like records of 151+ (round 19, agent multi)."""
import sys, json, statistics as st, collections
sys.path.insert(0, '/home/user/classy/elf/research/round19/moves/scripts')
from dag import load_puzzles, defs_of, gc, users_of
P = load_puzzles()
store = json.load(open(sys.argv[1] if len(sys.argv) > 1 else '/home/user/classy/elf/store/best.json'))
rows = []
agg = collections.Counter(); bitsh = collections.Counter(); reachh = collections.Counter()
opsh = collections.Counter(); opsp = collections.Counter(); fan = collections.Counter()
kind = collections.Counter()
for pid, rec in sorted(store.items()):
    p = P[pid]; n = len(p['targets']); L = rec['len']
    if L < 151 or L / n < 5: continue
    S = set(p['sv']); D, order = defs_of(rec['prog'], p['sv'], p['nreg'])
    D = gc(D, p['targets'], S); tset = set(p['targets'])
    U = users_of(D)
    order = [v for v in order if v in D]
    reach = {}
    for v in reversed(order):
        r = set([v]) if v in tset else set()
        for u in U.get(v, ()):
            r |= reach[u]
        reach[v] = r
    lvl = {}
    for v in order:
        lvl[v] = 1 + max(lvl.get(x, 0) for x in D[v][1:])
    sh = [v for v in order if len(reach[v]) >= 2]
    pr = [v for v in order if len(reach[v]) < 2]
    # shared values that are targets themselves
    sht = [v for v in sh if v in tset]
    for v in sh:
        bitsh[min(v.bit_length() // 5 * 5, 60)] += 1
        reachh[min(len(reach[v]), 10) if len(reach[v]) < 10 else (10 if len(reach[v]) < n // 2 else 99)] += 1
        opsh[D[v][0]] += 1; fan[min(len(U.get(v, ())), 6)] += 1
        a, b = D[v][1:]
        ka = 'S' if a in S else ('h' if len(reach[a]) >= 2 else 'p')
        kb = 'S' if b in S else ('h' if len(reach[b]) >= 2 else 'p')
        kind[''.join(sorted(ka + kb))] += 1
    for v in pr:
        opsp[D[v][0]] += 1
    # private chain per target: values with reach == {t}
    pc = collections.Counter()
    for v in pr:
        for t in reach[v]: pc[t] += 1
    # leaves of private cone: operands that are shared/start
    tb = st.mean(t.bit_length() for t in p['targets'])
    rows.append(dict(pid=pid, L=L, n=n, vals=len(order), shared=len(sh), private=len(pr), sh_t=len(sht),
                     tbits=tb, shbits=st.median(v.bit_length() for v in sh) if sh else 0,
                     maxlvl=max(lvl.values()), shlvl=st.mean(lvl[v] for v in sh) if sh else 0,
                     pc=sorted(pc.values()), nstart=len(p['sv']), dup=L - len(order)))
json.dump(rows, open('/home/user/classy/elf/research/round19/multi/data/char.json', 'w'))
N = len(rows); TL = sum(r['L'] for r in rows)
print('puzzles', N, 'instr', TL, 'targets', sum(r['n'] for r in rows))
print('shared values', sum(r['shared'] for r in rows), 'share of instr %.1f%%' % (100 * sum(r['shared'] for r in rows) / TL))
print('private values', sum(r['private'] for r in rows), 'non-value instr (moves/dups)', sum(r['dup'] for r in rows))
print('shared values that are targets', sum(r['sh_t'] for r in rows))
for band in ((151, 200), (201, 999)):
    rr = [r for r in rows if band[0] <= r['L'] <= band[1]]
    if not rr: continue
    print(band, 'n', len(rr), 'mean L %.1f targets %.1f starts %.1f shared %.1f private %.1f priv/target %.2f tbits %.1f med shared bits %.1f maxlvl %.1f' % (
        st.mean(r['L'] for r in rr), st.mean(r['n'] for r in rr), st.mean(r['nstart'] for r in rr), st.mean(r['shared'] for r in rr),
        st.mean(r['private'] for r in rr), sum(r['private'] for r in rr) / sum(r['n'] for r in rr),
        st.mean(r['tbits'] for r in rr), st.mean(r['shbits'] for r in rr), st.mean(r['maxlvl'] for r in rr)))
tot = sum(bitsh.values())
print('shared bit sizes', {k: '%.1f%%' % (100 * v / tot) for k, v in sorted(bitsh.items())})
print('shared reach (targets depending; 10 = 10..n/2, 99 = n/2+)', {k: '%.1f%%' % (100 * v / tot) for k, v in sorted(reachh.items())})
print('shared fanout (direct users)', {k: '%.1f%%' % (100 * v / tot) for k, v in sorted(fan.items())})
print('shared ops', {k: '%.1f%%' % (100 * v / tot) for k, v in opsh.items()})
tp = sum(opsp.values()); print('private ops', {k: '%.1f%%' % (100 * v / tp) for k, v in opsp.items()})
print('shared operand kinds (S start, h shared, p private?)', {k: '%.1f%%' % (100 * v / tot) for k, v in kind.items()})
pcs = collections.Counter(min(x, 8) for r in rows for x in r['pc'])
tt = sum(pcs.values()); print('private chain size per target', {k: '%.1f%%' % (100 * v / tt) for k, v in sorted(pcs.items())})
