"""Independent re-check of data/controls.json: programs valid under src/validate.py, witness replays from pool values only."""
import json,sys
sys.path.insert(0,'/home/user/classy/elf/src'); sys.path.insert(0,'/home/user/classy/elf/research/round19/moves/scripts')
from validate import run; from dag import *
P=load_puzzles(); C=json.load(open('/home/user/classy/elf/research/round19/moves/data/controls.json'))['controls']
for c in C:
    p=P[c['puzzle']]
    assert run(p['sv'],p['targets'],p['limit'],c['old_prog'],48) is None and len(c['old_prog'])==c['old_len']
    if c['new_prog']: assert run(p['sv'],p['targets'],p['limit'],c['new_prog'],48) is None and len(c['new_prog'])==len(c['old_prog'])-c['gain'], c['cid']
    Do,_=defs_of(c['old_prog'],p['sv']); V=set(Do)|set(p['sv']); rem=set(c['removed_values']); have=V-rem
    U=users_of(Do); assert not (set(c['leaves']) & desc(U,c['target'])), c['cid']
    for op,a,b,r in c['witness']:
        assert a in have and b in have, (c['cid'],a,b)
        x=a+b if op=='+' else abs(a-b) if op=='-' else a*b if op=='*' else max(a,b)//min(a,b)
        assert x==r and 1<=r<=p['limit']; have.add(r)
    assert p['targets'][c['target_index']]==c['target'] and c['target'] in have and len(c['witness'])==c['depth']
    # every kept value must still be derivable: its old recipe reads no removed value unless the witness rebuilt it
    for v,(op,a,b) in Do.items():
        if v in rem: continue
        assert a in have and b in have, ('kept value reads removed', c['cid'])
print('all ok',len(C))
