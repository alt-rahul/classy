import json, os, collections, sys
H='/home/user/classy/elf/research/round15/shapes/out/'
def rd(f): return [json.loads(l) for l in open(H+f)] if os.path.exists(H+f) else []
print('== mini')
for r in rd('mini.jsonl'):
    lb=r['exact_opt'] if r['exact_opt'] else r['exact_lb']
    print('| %s | %d | %d | %d | %d | %s | %s |'%(r['id'],r['n0'],len(r['targets']),r['cut_frontier'],r['walk'],r['exact_opt'] if r['exact_opt'] else '>= %d'%r['exact_lb'],'walk optimal' if lb==r['walk'] else 'open (gap <= %d)'%(r['walk']-lb)))
print('== walkconv')
g=collections.defaultdict(list)
for r in rd('walkconv.jsonl'): g[(r['id'],r['src'])].append(r)
for (k,s),v in sorted(g.items()): print('| %s | %s | %d | %s | %d |'%(k,s,v[0]['start'],' / '.join(str(x['end']) for x in v),v[0]['store']))
for tag in ('ctl2_43c','ctl2_531','cur_small','ctl_43c','ctl_531','ctl_531b'):
    R=rd(tag+'.jsonl')
    if not R: continue
    W=rd(tag+'.windows.jsonl')
    c=collections.Counter(w['res'] for w in W)
    print('==',tag,'programs',len(R),'slack known',sum(r['start']-r['cur_store'] for r in R),'recovered',sum(r['start']-r['end'] for r in R),'windows',len(W),dict(c))
    ex=collections.Counter((w['excl'],w['res']) for w in W)
    print('   by exclusive helpers:',sorted(ex.items()))
    for r in R: print('   ',r['id'],r['start'],'->',r['end'],'store',r['cur_store'],r['stat'])
