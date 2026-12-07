# Large-program control: 12 random-like puzzles (pclass 'rand', frontier length >= 200), their 20 Nov store programs
# (git 531da57, 5-25 instructions longer than today's store) as engine inputs. Read-only on store/ and kaggle/.
import sys, json, random, os
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P, store, cls, FAM, check
sys.path.insert(0, '/home/user/classy/elf/kaggle')
from runner import enc_elf
st = store('work'); old = store('531da57')
C = sorted(k for k in st if k in P and cls(k) == 'rand' and len(st[k]['prog']) >= 200)
ok = [k for k in C if 5 <= len(old[k]['prog']) - len(st[k]['prog']) <= 25 and check(P[k], old[k]['prog']) is None]
b50 = [k for k in ok if max(P[k].targets).bit_length() <= 52]; b60 = [k for k in ok if k not in b50 and k != 'scored_0167']
random.seed(2026); pick = sorted(random.sample(b50, 5) + random.sample(b60, 6) + ['scored_0167'])
os.makedirs('in', exist_ok=True); rows = []
for k in pick:
    p = P[k]; q = old[k]['prog']; L = len(st[k]['prog'])
    open('in/%s.txt' % k, 'w').write(enc_elf(p, q))
    rows.append({'k': k, 'start': len(q), 'front': L, 'slack': len(q) - L, 'bits': max(p.targets).bit_length(), 'T': len(p.targets), 'fam': FAM.get(k)})
    print(k, len(q), L, len(q) - L, max(p.targets).bit_length(), len(p.targets), FAM.get(k))
json.dump(rows, open('control.json', 'w'), indent=1)
print('eligible', len(ok), 'picked', len(pick), 'slack total', sum(r['slack'] for r in rows))
