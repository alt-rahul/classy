"""Stage 1 inputs: P-block files of (a) today's store programs of the 12 learn puzzles + 12 random-like ('rand') puzzles
picked with random.seed(11), (b) the 28 Nov programs of the learn puzzles (copied from research/round10/learn/in/)."""
import sys, json, random, os, shutil
R = '/home/user/classy/elf'
sys.path.insert(0, R + '/src'); sys.path.insert(0, R + '/kaggle')
from common import load_puzzles
import queues
P = {p.id: p for p in load_puzzles()}; FAM = queues.families()
st = json.load(open(R + '/store/best.json'))
D = os.path.dirname(os.path.abspath(__file__))
def pblock(pid, prog, extra_targets=()):
    p = P[pid]; t = list(p.targets) + list(extra_targets)
    s = ['P', pid, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(t))] + [str(x) for x in t] + [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'
if __name__ == '__main__':
    learn = json.load(open(R + '/research/round10/learn/pick.json'))
    rnd = sorted(k for k in P if queues.pclass(P[k], FAM.get(k)) == 'rand')
    random.seed(11); rpick = sorted(random.sample(rnd, 12))
    json.dump({'learn': learn, 'rand': rpick}, open(D + '/s1/pick_s1.json', 'w'))
    os.makedirs(D + '/s1/cur', exist_ok=True); os.makedirs(D + '/s1/nov28', exist_ok=True)
    for pid in learn + rpick:
        open(D + '/s1/cur/in_%s.txt' % pid, 'w').write(pblock(pid, st[pid]['prog']))
        print(pid, queues.pclass(P[pid], FAM.get(pid)), FAM.get(pid), st[pid]['len'], len(P[pid].targets), max(P[pid].targets).bit_length())
    NB = ["scored_0508", "scored_0475", "scored_0706", "scored_0440", "scored_0526", "scored_0106", "scored_0110", "scored_0183", "scored_0244", "scored_0345", "scored_0352"]
    os.makedirs(D + '/s1/nb11', exist_ok=True)   # extra: the notebook's own live puzzles, today's store programs
    for pid in NB: open(D + '/s1/nb11/in_%s.txt' % pid, 'w').write(pblock(pid, st[pid]['prog']))
    for pid in learn:
        shutil.copy(R + '/research/round10/learn/in/in_%s.txt' % pid, D + '/s1/nov28/in_%s.txt' % pid)
