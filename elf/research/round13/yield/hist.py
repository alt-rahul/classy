# per-commit history of store/best.json: who lowered what (own = kg:/loc:/s*, public = pub*, peer)
import json,subprocess,collections,pickle,os
out=subprocess.check_output(['git','log','--reverse','--format=%H %at','--','store/best.json']).decode().split('\n')
snaps=[]
for l in out:
    if not l: continue
    h,t=l.split()
    try: b=json.loads(subprocess.check_output(['git','show',h+':elf/store/best.json'],stderr=subprocess.DEVNULL))
    except Exception:
        try: b=json.loads(subprocess.check_output(['git','show',h+':store/best.json'],stderr=subprocess.DEVNULL))
        except Exception as e: print('skip',h[:7]); continue
    snaps.append((h[:7],int(t),{k:(v['len'],v.get('tag','')) for k,v in b.items()}))
b=json.load(open('store/best.json'))
snaps.append(('WORK',int(os.path.getmtime('store/best.json')),{k:(v['len'],v.get('tag','')) for k,v in b.items()}))
pickle.dump(snaps,open('research/round13/yield/hist.pkl','wb'))
import time
def cls(t):
    if t.startswith('pub'): return 'pub'
    if t.startswith('kg:'): return 'kg'
    if t.startswith('peer'): return 'peer'
    return 'own_other'
prev=None
for h,t,s in snaps:
    tot=sum(v[0] for v in s.values())
    line=''
    if prev:
        c=collections.Counter(); n=collections.Counter()
        for k,(l,tag) in s.items():
            pl=prev[k][0]
            if l<pl: c[cls(tag)]+=pl-l; n[cls(tag)]+=1
        line=' '.join('%s -%d(%d)'%(a,c[a],n[a]) for a in c)
    print(h,time.strftime('%m-%d %H:%M',time.gmtime(t)),tot,line)
    prev=s
