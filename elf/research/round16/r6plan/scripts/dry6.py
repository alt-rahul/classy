"""`sc.py dryrun` of the round-6 files in the real launch order (nothing pushed). dry4.py harvests every kernel at
once; here the slots relaunch as they will on 20 Dec: g11 is harvested first and not relaunched (GPU quota), then
c01 + c02 (l12), then c04 (l3), then c03 (l3) + c05 (l3ctl), each while the later kernels still hold their puzzles.

  python3 research/round16/r6plan/scripts/dry6.py --tree X/elf --dir research/round16/r6plan [--prefix queue_r6]
          [--per-l12 11] [--per-l3 20] [--per-l3ctl 14] [--unreached-g11 N] [--unreached N]

--unreached N: the last N puzzles of every harvested kernel's list count as not started (they stay eligible).
Same substitutions as dry4.py (teammate state, simulated passes, teammate exclusion list, one state for all calls)."""
import collections, glob, json, os, sys, types
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle')); sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
A = sys.argv[1:]
opt = lambda n, d=None: A[A.index(n) + 1] if n in A else d
X, D, PRE = opt('--tree'), os.path.abspath(opt('--dir')), opt('--prefix', 'queue_r6')
os.environ['FLEET_STATE'] = os.path.join(X, 'store/kaggle_state_teammate.json')
import sc, queues, fleet   # noqa: E402
S = json.load(open(os.environ['FLEET_STATE']))
npass = collections.Counter()
for tag, s in sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*')))):
    for k in s.get('done', []) + s.get('partial', []): npass[k] += 1
order = {}   # a kernel runs its puzzles in the order of its queue file
for f in ('L12', 'L3', 'L3ctl'):
    for i, it in enumerate(json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue_r5_%s.json' % f)))['items']): order.setdefault(it['k'], i)


def harvest(n, un):
    sl = S['slots'][n]; ids = sorted(sl['ids'], key=lambda k: order.get(k, 0)); keep = len(ids) - un
    for k in ids[:keep]: npass[k] += 1
    sl['state'] = 'done'
    print('simulated harvest of %s: %d passes, %d not started' % (n, keep, un))


for n in ('elf-t01',):
    if S['slots'].get(n, {}).get('profile') == 'tasks_tpu': S['slots'][n]['state'] = 'done'
queues.slowcool_done = lambda count=False: dict(npass) if count else {k: 'sim' for k in npass}
_paths = queues.slowcool_paths
queues.slowcool_paths = lambda c: (_paths(c)[0], os.path.join(X, 'kaggle/slowcool/exclude.json'))
fleet.load_state = lambda: S
sc.copy = types.SimpleNamespace(deepcopy=lambda x: x)
PER = {'tasks_slowcool_l12': opt('--per-l12'), 'tasks_slowcool_l3': opt('--per-l3'), 'tasks_slowcool_l3ctl': opt('--per-l3ctl')}
_pc = sc.profile_cfg
def _pc2(name=sc.PNAME):
    cfg, pc, src = _pc(name)
    if PER.get(name): pc['slowcool'] = dict(pc['slowcool'], per_kernel=int(PER[name]))
    return cfg, pc, src
sc.profile_cfg = _pc2
n_run = [0]


def run(profile, f, slots, label):
    print('--- %s: %s <- %s_%s.json' % (label, profile, PRE, f)); sys.stdout.flush()
    sc.cmd_dryrun(['--profile', profile, '--slots', str(slots), '--queue', os.path.join(D, '%s_%s.json' % (PRE, f))])
    for n in list(S['slots']):   # keep the reservation of the kernels just planned under names of their own
        if S['slots'][n].get('profile') == profile and S['slots'][n].get('state') == 'pushed' and 'pushed_at' in S['slots'][n] and n.count('_') == 0 \
                and S['slots'][n].get('tag') is None:
            n_run[0] += 1; S['slots']['dry%d_%s' % (n_run[0], n)] = S['slots'].pop(n)


UN = int(opt('--unreached', 0))
harvest('elf-g11', int(opt('--unreached-g11', UN)))
harvest('elf-c01', UN); harvest('elf-c02', UN); run('tasks_slowcool_l12', 'L12', 2, 'about 09:50 UTC, c01 + c02')
harvest('elf-c04', UN); run('tasks_slowcool_l3', 'L3', 1, 'about 10:45 UTC, c04')
harvest('elf-c03', UN); harvest('elf-c05', UN)
run('tasks_slowcool_l3', 'L3', 1, 'about 11:50 UTC, c03'); run('tasks_slowcool_l3ctl', 'L3ctl', 1, 'about 11:50 UTC, c05')
run('tasks_slowcool_tpu', 'tpu', 1, 'whenever t01 v5 is harvested')
