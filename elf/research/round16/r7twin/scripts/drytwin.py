"""`sc.py dryrun` of profile tasks_slowcool_rep16 in the launch order of 21 Dec (nothing pushed, no Kaggle call).
Adapted from research/round16/r7plan/scripts/dry7.py.

  python3 research/round16/r7twin/scripts/drytwin.py --tree X/elf [--rep16 c02,c03,c04,c05] [--queue F.json]

X/elf = a `git archive` extract of the teammate branch (state, fleet config, exclude.json, kernel outputs). The store
is ours (store/best.json). Pass counts come from the extract's kernel outputs, as the fleet counts them. A simulated
harvest counts every puzzle of that kernel as passed. Kernel texts go to the git-ignored kaggle/build/slowcool_dryrun/.
Order: now (before g11) | 00:00 g11 (gpu, queue_r7_L12, 11) | ~07:30 c01 + c02 harvested, c01 l12 (queue_r7_L12, 11),
c02 rep16 | ~08:50 c04 + c05 harvested | ~09:50 c03 harvested | ~11:00 g11 harvested | ~18:30 c01 harvested.
At each step every free rep16 slot asks for work, in slot order, as fleet.py cmd_poll does; a slot without work stays
free and asks again at the next step."""
import collections, glob, json, os, sys, types
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle')); sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
A = sys.argv[1:]
opt = lambda n, d=None: A[A.index(n) + 1] if n in A else d
X = opt('--tree'); REP = ['elf-' + s for s in opt('--rep16', 'c02,c03,c04,c05').split(',')]
RQ = opt('--queue')   # another rep16 queue file than the profile's (e.g. the round-7 items with max_passes unchanged)
os.environ['FLEET_STATE'] = os.path.join(X, 'store/kaggle_state_teammate.json')
os.environ['FLEET_CONFIG'] = os.path.join(X, 'kaggle/fleet_config.teammate.json')
import sc, queues, fleet, common   # noqa: E402
S = json.load(open(os.environ['FLEET_STATE']))
npass = collections.Counter()
for tag, s in sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*')))):
    for k in s.get('done', []) + s.get('partial', []): npass[k] += 1
queues.slowcool_done = lambda count=False: dict(npass) if count else {k: 'sim' for k in npass}
_paths = queues.slowcool_paths
queues.slowcool_paths = lambda c: (_paths(c)[0], os.path.join(X, 'kaggle/slowcool/exclude.json'))
fleet.load_state = lambda: S
sc.copy = types.SimpleNamespace(deepcopy=lambda x: x)   # cmd_dryrun's reservations stay in S (the held set)
PFX = ['elf-c']
_pc = sc.profile_cfg
def _pc2(name=sc.PNAME):
    cfg, pc, src = _pc(name)
    cfg = dict(cfg, slot_prefix=PFX[0])
    if name == 'tasks_slowcool_gpu': pc['slowcool'] = dict(pc['slowcool'], per_kernel=11)
    return cfg, pc, src
sc.profile_cfg = _pc2
REAL = {}   # real slot name -> key of its simulated kernel in S['slots']


def run(profile, queue, slot):
    """One launch of `slot` on `profile`; True if it got tasks (then the slot holds its puzzles)."""
    PFX[0] = slot + '#'
    before = set(S['slots'])
    args = ['--profile', profile, '--slots', '1'] + (['--queue', os.path.join(ROOT, queue)] if queue else [])
    sc.cmd_dryrun(args); sys.stdout.flush()
    new = [n for n in S['slots'] if n not in before or n.startswith(PFX[0]) or (n == 'elf-g01' and profile.endswith('gpu'))]
    new = [n for n in new if S['slots'][n].get('state') == 'pushed' and S['slots'][n].get('tag') is None]
    for n in new: REAL[slot] = n
    return bool(new)


def harvest(slot):
    n = REAL.get(slot, slot); sl = S['slots'][n]
    for k in sl['ids']: npass[k] += 1
    sl['state'] = 'done'
    print('    simulated harvest of %s: %d passes counted' % (slot, len(sl['ids'])))


free = []
def rep16(label):
    print('--- %s: free rep16 slots %s' % (label, ','.join(s[4:] for s in free) or 'none'))
    for slot in list(free):
        if run('tasks_slowcool_rep16', RQ, slot): free.remove(slot)


print('### step 0, now (before the 00:00 g11 launch): what one rep16 slot would get if it launched now')
n0 = set(S['slots']); run('tasks_slowcool_rep16', RQ, 'elf-now')
for n in set(S['slots']) - n0: S['slots'].pop(n)   # only a look: no kernel is kept
REAL.pop('elf-now', None)
print('### 00:00 UTC: g11 (gpu, queue_r7_L12, 11 per kernel)')
run('tasks_slowcool_gpu', 'kaggle/slowcool/queue_r7_L12.json', 'elf-g11')
print('### about 07:30: c01 + c02 harvested; c01 relaunches on l12 (queue_r7_L12, 11); c02 on rep16')
harvest('elf-c01'); harvest('elf-c02')
S['slots'].pop('elf-c01', None); S['slots'].pop('elf-c02', None)
run('tasks_slowcool_l12', 'kaggle/slowcool/queue_r7_L12.json', 'elf-c01')
free += [s for s in REP if s == 'elf-c02']; rep16('about 07:30')
print('### about 08:50: c04 + c05 (v19, carried repeats first) harvested')
harvest('elf-c04'); harvest('elf-c05')
free += [s for s in REP if s in ('elf-c04', 'elf-c05')]; free.sort(); rep16('about 08:50')
print('### about 09:50: c03 harvested')
harvest('elf-c03'); free += [s for s in REP if s == 'elf-c03']; free.sort(); rep16('about 09:50')
print('### about 11:00: g11 harvested')
harvest('elf-g11'); rep16('about 11:00')
print('### about 18:30: c01 (07:30 relaunch) harvested; c01 relaunches on l12')
harvest('elf-c01'); run('tasks_slowcool_l12', 'kaggle/slowcool/queue_r7_L12.json', 'elf-c01'); rep16('about 18:30')
print('### rep16 kernels planned: %s' % ', '.join('%s %s' % (s[4:], ','.join(S['slots'][REAL[s]]['ids'])) for s in REP if s in REAL))
print('### rep16 slots never used: %s' % (','.join(s[4:] for s in free) or 'none'))
