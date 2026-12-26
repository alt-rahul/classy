"""Oracle-test input from positive controls.

moves controls (research/round19/moves/data/controls.json, read-only): pool = every value of old_prog (starts included)
except removed_values and the values that depend on the target; c = depth (new instructions of the known rebuild).
Own controls (data/controls_own.jsonl): pool = closure K recorded by pairs.py is not stored, so it is recomputed the
same way (old values minus X's private chain E, closed with the old derivations); c = depth.
Writes data/otest_moves.txt and data/otest_own.txt: "Q name c X L n k1 .. kn" plus data/otest_meta.json.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import dag

HERE = os.path.dirname(os.path.abspath(__file__))
MOVES = os.path.join(HERE, '..', '..', 'moves', 'data', 'controls.json')


def descendants(X, deriv):
    users = dag.users(deriv)
    out = set(); st = [X]
    while st:
        v = st.pop()
        for u in users.get(v, ()):
            if u not in out:
                out.add(u); st.append(u)
    return out


def main():
    P = dag.puzzles(); C = dag.classes(P)
    meta = {}
    with open(os.path.join(HERE, '..', 'data', 'otest_moves.txt'), 'w') as f:
        for c in json.load(open(MOVES))['controls']:
            p = P[c['puzzle']]; T = c['target']
            X = c['witness'][-1][3]   # 10 entries rebuild a helper value that the target is then computed from
            vo, do_ = dag.run(p, c['old_prog'])
            pool = (set(p.sv) | set(vo)) - set(c['removed_values']) - descendants(T, do_) - descendants(X, do_) - {X, T}
            name = 'm%s' % c['cid'] if 'cid' in c else 'm%s_%d' % (c['puzzle'], c['target_index'])
            name = name.replace(' ', '_')
            meta[name] = {'src': 'moves', 'puzzle': c['puzzle'], 'cls': c['cls'], 'depth': c['depth'], 'removed': c['removed'],
                          'gain': c['gain'], 'bits': c['target_bits'], 'shape': c['shape'], 'pcls': C[c['puzzle']],
                          'date': c['event'].get('date', '') if isinstance(c['event'], dict) else ''}
            f.write('Q %s %d %d %d %d %s\n' % (name, c['depth'], X, p.limit, len(pool), ' '.join(map(str, sorted(pool)))))
    with open(os.path.join(HERE, '..', 'data', 'otest_own.txt'), 'w') as f:
        for i, line in enumerate(open(os.path.join(HERE, '..', 'data', 'controls_own.jsonl'))):
            d = json.loads(line)
            if d['cls'] != 'rand' or d['depth'] < 3:
                continue
            p = P[d['k']]; X = d['X']; starts = set(p.sv)
            vo, do_ = dag.run(p, d['old'])
            tg = [t for t in p.targets if t not in starts]
            E = dag.exclusive_cone(X, do_, starts, tg) | {X}
            K = set(starts)
            for v in vo:
                if v not in E:
                    op, a, b = do_[v]
                    if a in K and b in K:
                        K.add(v)
            K -= descendants(X, do_)
            name = 'o%d_%s' % (i, d['k'])
            meta[name] = {'src': 'own', 'puzzle': d['k'], 'cls': d['kind'], 'depth': d['depth'], 'removed': d['oldchain'],
                          'gain': d['gain'], 'bits': X.bit_length(), 'shape': '', 'pcls': d['cls'], 'date': d['t_new']}
            f.write('Q %s %d %d %d %d %s\n' % (name, d['depth'], X, p.limit, len(K), ' '.join(map(str, sorted(K)))))
    json.dump(meta, open(os.path.join(HERE, '..', 'data', 'otest_meta.json'), 'w'), indent=0)
    print(len(meta))


if __name__ == '__main__':
    main()
