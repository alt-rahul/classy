# All random-like puzzles: register need of the current store program (fit48, cap 44, 2 s) vs public gain since 28 Nov
import sys, pickle, time
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn'); sys.path.insert(0, '/home/user/classy/elf/research/round9/regwall')
from lib import *
import fit48, valueset
old = store('1d32806'); new = store('work'); out = []
for pid in sorted(P):
    if cls(pid) != 'rand': continue
    p = P[pid]; r = {}
    for nm, st_ in (('old', old), ('new', new)):
        steps = valueset.prog_values(p.sv, st_[pid]['prog'], p.nreg); v, rec = valueset.steps_to_valueset(p.sv, steps)
        r[nm] = min(48, fit48.fit(p, v, rec, nreg=44, secs=2, rounds=1, seed=1, log=lambda *a: None)[0]) if not (nm == 'new' and old[pid]['prog'] == new[pid]['prog']) else r['old']
    out.append(dict(pid=pid, lo=old[pid]['len'], ln=new[pid]['len'], fo=r['old'], fn=r['new'], fam=FAM[pid], dig=len(str(max(p.targets)))))
    pickle.dump(out, open('regall.pkl', 'wb'))
