"""Stage 2 random-like control (the d2 move's own domain; not part of the kill rule): 12 'rand' puzzles picked with
random.seed(20) among those the public shortened by >= 8 since 20 Nov, from their 20 Nov programs (git 531da57)."""
import sys, json, random, os, subprocess
from mkin import P, FAM, st, pblock, D
import queues
o20 = json.loads(subprocess.check_output(['git', '-C', '/home/user/classy/elf', 'show', '531da57:./store/best.json']))
R = sorted(k for k in P if queues.pclass(P[k], FAM.get(k)) == 'rand' and k in o20 and o20[k]['len'] - st[k]['len'] >= 8 and o20[k]['len'] < 400)
random.seed(20); pick = sorted(random.sample(R, 12))
os.makedirs(D + '/s2/rand20', exist_ok=True)
for pid in pick:
    open(D + '/s2/rand20/in_%s.txt' % pid, 'w').write(pblock(pid, o20[pid]['prog']))
    print(pid, FAM.get(pid), '20Nov', o20[pid]['len'], 'now', st[pid]['len'], 'drop', o20[pid]['len'] - st[pid]['len'], 'bits', max(P[pid].targets).bit_length())
print('pool', len(R), 'slack', sum(o20[k]['len'] - st[k]['len'] for k in pick))
json.dump(pick, open(D + '/s2/rand20/pick.json', 'w'))
