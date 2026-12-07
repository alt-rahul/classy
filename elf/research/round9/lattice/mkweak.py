"""weak starting programs for the positive control: public constructor (elfopt --construct 1) + T s of its LNS.
usage: mkweak.py T id... -> weak/<id>.json"""
import subprocess
from common_lat import *
EXE = os.path.join(ROOT, 'kaggle/build/elfopt')
def enc(p, prog):
    return 'P %s %d %s %d %s %d %d %d\n' % (p.id, len(p.sv), ' '.join(map(str, p.sv)), len(p.targets), ' '.join(map(str, p.targets)),
                                         p.limit, p.nreg, len(prog)) + ''.join('%s %d %d %d\n' % tuple(x) for x in prog)
st = load_store(); T = sys.argv[1]
for pid in sys.argv[2:]:
    p = P[pid]; prog = st[pid]['prog']; pad = prog + [prog[-1]] * 200
    r = subprocess.run(['nice', '-n', '15', EXE, '--construct', '1', '--time', T, '--seed', '1'], input=enc(p, pad),
                       capture_output=True, text=True)
    lines = r.stdout.strip().split('\n')[1:]
    weak = [[l.split()[0]] + list(map(int, l.split()[1:])) for l in lines]
    assert pcheck(p, weak) is None
    json.dump(weak, open('weak/%s.json' % pid, 'w'))
    print(pid, 'stored', len(prog), 'weak', len(weak), '%+.0f%%' % (100 * (len(weak) / len(prog) - 1)), flush=True)
