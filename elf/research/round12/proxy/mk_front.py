# pick four random-like frontier programs of length >= 200 from store/best.json (read-only), seed 12, and write engine inputs
import sys, random, os
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P, store, cls, FAM
sys.path.insert(0, '/home/user/classy/elf/kaggle')
from runner import enc_elf
st = store('work')
C = sorted(k for k in st if k in P and cls(k) == 'rand' and len(st[k]['prog']) >= 200)
print('candidates', len(C))
random.seed(12); pick = sorted(random.sample(C, 4))
os.makedirs('inputs', exist_ok=True)
for k in pick:
    p = P[k]; prog = st[k]['prog']
    open('inputs/in_%s.txt' % k, 'w').write(enc_elf(p, prog))
    print(k, len(prog), 'targets', len(p.targets), 'max bits', max(p.targets).bit_length(), 'family', FAM.get(k))
