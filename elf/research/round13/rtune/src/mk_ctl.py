# rtune control: 20 random-like puzzles (pclass 'rand'), today's store length 110-199, 5 per length band
# (110-139, 140-159, 160-179, 180-199), started from their 20 Nov store programs (git 531da57) with 5-25 slack.
import sys, json, random, os
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P, store, FAM
sys.path.insert(0, '/home/user/classy/elf/kaggle')
from runner import enc_elf
H = '/home/user/classy/elf/research/round13/rtune/'
el = json.load(open(H + 'inventory.json'))
old = store('531da57'); st = store('work')
bands = [(110, 139), (140, 159), (160, 179), (180, 199)]
random.seed(2026); pick = []
for lo, hi in bands:
    c = sorted(r[0] for r in el if lo <= r[1] <= hi); pick += random.sample(c, 5)
pick.sort(); rows = []
os.makedirs(H + 'in', exist_ok=True)
for k in pick:
    p = P[k]; q = old[k]['prog']; L = len(st[k]['prog'])
    open(H + 'in/%s.txt' % k, 'w').write(enc_elf(p, q))
    rows.append({'k': k, 'start': len(q), 'today': L, 'slack': len(q) - L, 'bits': max(p.targets).bit_length(), 'T': len(p.targets), 'fam': FAM.get(k)})
    print(k, len(q), L, len(q) - L, max(p.targets).bit_length(), len(p.targets), FAM.get(k))
json.dump(rows, open(H + 'control.json', 'w'), indent=1)
print('picked', len(pick), 'slack total', sum(r['slack'] for r in rows))
