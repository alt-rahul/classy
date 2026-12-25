import json, collections, random, sys
B='/home/user/classy/elf/research/round19/moves/'
A=json.load(open(B+'runs/controls_A.json')); Bc=json.load(open(B+'runs/controls_B.json'))
extra=[]
try: extra=json.load(open(B+'runs/controls_A_hist.json'))
except Exception: pass
rnd=random.Random(19)
ex=[c for c in extra if 3<=c['depth']<=8 and c['old_len']>=100]
rnd.shuffle(ex); ex.sort(key=lambda c:(c['new_prog'] is None, c['gain']))
cnt=collections.Counter(); pz=collections.Counter(); ex2=[]
for c in ex:
    if cnt[c['depth']]>=14 or pz[c['puzzle']]>=1: continue
    cnt[c['depth']]+=1; pz[c['puzzle']]+=1; ex2.append(c)
sel=list(A)+ex2
quota={1:4,2:6,3:14,4:16,5:18,6:20,7:17,8:20}
Bc=[c for c in Bc if c['old_len']>=100]
for d,q in quota.items():
    X=[c for c in Bc if c['depth']==d]
    rnd.shuffle(X)
    X.sort(key=lambda c:(c['gain']))        # gain 1 first: removed = depth + 1, the tight case
    seen=collections.Counter(); n=0
    for c in X:
        if n>=q: break
        if seen[c['puzzle']]>=1: continue
        seen[c['puzzle']]+=1; sel.append(c); n+=1
for i,c in enumerate(sel): c['cid']='c%03d'%i
meta=dict(version=sys.argv[1] if len(sys.argv)>1 else 'v1', made='round 19 moves agent', n=len(sel),
  format='controls[i]: puzzle, cls (A = real store program, B = hybrid), old_prog and new_prog in store format ([[op,a,b,dst],...], both valid for 48 registers unless new_prog is null), target_index into the puzzle targets list, depth = number of new instructions of the known rebuild, removed = old instructions it frees, gain = removed - depth, witness = the new instructions as [op, a_value, b_value, result_value] in order, leaves = old values the witness reads, pool_size = number of old values (starting values included) the rebuild may read',
  classes={'A':'old_prog is the store program before a public improvement; the rebuild of one target copied from the later public program saves gain instructions by itself; new_prog is our splice (null if our scheduler did not fit 48 registers; the value-level witness is still valid)',
           'B':'new_prog is a public improvement N as stored; old_prog is N with ONE target put back to the recipe the previous store program used (valid, 1-3 longer, scheduled by us). The single-target rebuild old_prog -> new_prog is exact by construction'},
  depth_hist=dict(sorted(collections.Counter(c['depth'] for c in sel).items())), cls_hist=dict(collections.Counter(c['cls'] for c in sel)),
  licence='programs come from the store history; their public sources are listed in THIRD_PARTY.md (Apache 2.0 / CC0 datasets)')
json.dump(dict(meta=meta,controls=sel),open(B+'data/controls.json','w'),separators=(',',':'))
print(meta['n'],meta['depth_hist'],meta['cls_hist'])
