# inventory of random-like candidates for the rtune control (today's store 110-199, 20 Nov program 5-25 longer, valid)
import sys, json, collections
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P, store, cls, FAM, check
st = store('work'); old = store('531da57')
rows = []
for k in sorted(st):
    if k not in P or cls(k) != 'rand': continue
    L = len(st[k]['prog'])
    if not 110 <= L <= 199 or k not in old: continue
    s = len(old[k]['prog']) - L
    ok = check(P[k], old[k]['prog']) is None
    rows.append((k, L, len(old[k]['prog']), s, ok, max(P[k].targets).bit_length(), len(P[k].targets), FAM.get(k)))
el = [r for r in rows if r[4] and 5 <= r[3] <= 25]
print('rand 110-199:', len(rows), 'eligible:', len(el))
print('slack hist', collections.Counter(min(r[3] // 5 * 5, 40) for r in rows))
print('len bands eligible', collections.Counter(r[1] // 10 * 10 for r in el))
print('bits eligible', collections.Counter(r[5] for r in el))
print('fam eligible', collections.Counter(r[7] for r in el))
json.dump(el, open('inventory.json', 'w'))
