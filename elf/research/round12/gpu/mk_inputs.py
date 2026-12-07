"""Inputs: the 20 Nov control (12 puzzles, P blocks) and frontier sets of pure puzzles from store/best.json."""
import json, os, random, sys
ROOT = '/home/user/classy/elf'
sys.path.insert(0, ROOT + '/src'); sys.path.insert(0, ROOT + '/kaggle')
import common, queues
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'inputs')
def enc(p, prog):
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets]
    s += [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'
ctl = ''.join(open(os.path.join(ROOT, 'research/round10/learn/in20', f)).read() for f in sorted(os.listdir(ROOT + '/research/round10/learn/in20')))
open(os.path.join(OUT, 'ctl20.txt'), 'w').write(ctl)
P = {p.id: p for p in common.load_puzzles()}; st = json.load(open(ROOT + '/store/best.json')); fam = queues.families()
ctl_ids = {'scored_' + k for k in '0895 0101 0749 0785 0071 0385 0778 0831 0686 0467 0833 0940'.split()}
pure = sorted(k for k, p in P.items() if queues.pclass(p, fam.get(k)) == 'pure' and k not in ctl_ids and st[k]['len'] + len(p.sv) <= 200)
rnd = random.Random(12); rnd.shuffle(pure)
for name, ids in (('front24a', pure[:24]), ('front24b', pure[24:48]), ('front48c', pure[48:96])):
    ids = sorted(ids)
    for k in ids: assert common.check(P[k], st[k]['prog']) is None
    open(os.path.join(OUT, name + '.txt'), 'w').write(''.join(enc(P[k], st[k]['prog']) for k in ids))
    json.dump({k: st[k]['len'] for k in ids}, open(os.path.join(OUT, name + '_len.json'), 'w'))
    print(name, len(ids), sum(st[k]['len'] for k in ids), min(st[k]['len'] for k in ids), max(st[k]['len'] for k in ids))
