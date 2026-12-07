import numpy as np, json, sys, zlib, time
from an1 import load, FN, NF
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
CTL = set('0895 0101 0749 0785 0071 0385 0778 0831 0686 0467 0833 0940'.split())
def lift(idx, y, s, fr=(0.05, 0.10, 0.20)):
    # per-state ranking: share of all positives that sit in each state's top fr of candidates, divided by fr
    o = np.lexsort((-s, idx)); idx, y = idx[o], y[o]
    st = np.r_[0, np.flatnonzero(np.diff(idx)) + 1]; n = np.diff(np.r_[st, len(idx)]); rank = np.arange(len(idx)) - np.repeat(st, n); nn = np.repeat(n, n)
    return [float(y[rank < np.ceil(f * nn)].sum() / max(y.sum(), 1) / (np.ceil(f * nn)[st].sum() / len(idx))) for f in fr]
def split(meta, idx):
    te = np.array([zlib.crc32(m['pid'].encode()) % 10 < 3 or m['pid'][-4:] in CTL for m in meta]); return te[idx]   # held out: 30% of puzzles + the 12 control puzzles
if __name__ == '__main__':
    X, meta = load(sys.argv[1]); idx = X[:, 0].astype(int); y = X[:, 1]; ok = X[:, 2] > 0; F = X[:, 3:]
    te = split(meta, idx); cl = np.array([m['cls'] for m in meta])[idx]; src = np.array([m['src'] for m in meta])[idx]
    print('train rows', (~te).sum(), 'test rows', te.sum(), 'test states', len(set(idx[te])), 'test puzzles', len({meta[i]['pid'] for i in set(idx[te])}))
    def report(name, s):
        for lab, m in (('all cands', te), ('swap-feasible (remOK)', te & ok), ('not feasible (up-moves)', te & ~ok), ('pure, remOK', te & ok & (cl == 'pure')), ('rand, remOK', te & ok & (cl == 'rand')), ('pure pub, remOK', te & ok & (cl == 'pure') & (src == 'pub')), ('pure pub, all', te & (cl == 'pure') & (src == 'pub'))):
            print('  %-10s %-26s pos %6d base %.4f  lift@5/10/20%%: %s' % (name, lab, y[m].sum(), y[m].mean(), ' '.join('%.2f' % v for v in lift(idx[m], y[m], s[m]))))
    rs = np.random.RandomState(1); tr = ~te & ((y > 0) | (rs.rand(len(y)) < 0.2)); wt = np.where(y > 0, 1.0, 5.0)   # negatives subsampled 1/5, weight 5
    report('remOK', ok.astype(float) + 1e-3 * np.random.rand(len(ok)))
    report('nrel', F[:, 2] + 1e-3 * np.random.rand(len(ok)))
    t = time.time(); g = HistGradientBoostingClassifier(max_iter=120, learning_rate=0.1, early_stopping=False, max_leaf_nodes=31, min_samples_leaf=200).fit(F[tr], y[tr], sample_weight=wt[tr]); sg = g.predict_proba(F)[:, 1]; print('gbt all-cands', time.time() - t); report('gbt', sg)
    g2 = HistGradientBoostingClassifier(max_iter=120, learning_rate=0.1, early_stopping=False, max_leaf_nodes=31, min_samples_leaf=100).fit(F[tr & ok], y[tr & ok], sample_weight=wt[tr & ok]); s2 = g2.predict_proba(F)[:, 1]; report('gbt|remOK', s2)
    g3 = HistGradientBoostingClassifier(max_iter=120, learning_rate=0.1, early_stopping=False, max_leaf_nodes=31, min_samples_leaf=100).fit(np.c_[F, ok][tr], y[tr], sample_weight=wt[tr]); s3 = g3.predict_proba(np.c_[F, ok])[:, 1]; report('gbt+ok', s3)
    np.save('data/%s.scores.npy' % sys.argv[1], np.c_[sg, s2, s3])
