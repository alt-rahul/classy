import json,sys
B=json.load(open('/home/user/classy/elf/store/best.json'))
secs=sys.argv[1]; seed=int(sys.argv[2])
for i,k in enumerate(sys.argv[3:]):
    p=B[k]['prog']
    print('J',k,secs,seed+i,len(p),' '.join('%s %d %d %d'%tuple(x) for x in p))
