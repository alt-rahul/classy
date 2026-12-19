"""`sc.py dryrun` of the round-4 files against the teammate state as it will be at a launch (nothing pushed).

  python3 research/round16/r4plan/scripts/dry4.py --tree X/elf --dir research/round16/r4plan [--prefix queue_r4]
          --at g11|harvest|tpu-now [--unreached 0.3] [--tpu-first] [--g11 l12|queue]

It calls sc.cmd_dryrun unchanged, with three substitutions: the fleet state is the teammate's with the kernels that
will have been harvested by then marked done; queues.slowcool_done counts the teammate's harvested outputs plus the
simulated passes of those kernels (--unreached: that share of each kernel's puzzles, from the end of its list, stays
not started); the exclusion list is the teammate's. One state is kept across the calls, so the reservation between
profiles is as in a fleet poll (c01..c05 in order). Kernel texts go to kaggle/build/slowcool_dryrun/ (git-ignored)."""
import collections, glob, json, os, sys, types
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle')); sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
A = sys.argv[1:]
opt = lambda n, d=None: A[A.index(n) + 1] if n in A else d
X, D, PRE, AT, UN = opt('--tree'), os.path.abspath(opt('--dir')), opt('--prefix', 'queue_r4'), opt('--at', 'harvest'), float(opt('--unreached', 0))
os.environ['FLEET_STATE'] = os.path.join(X, 'store/kaggle_state_teammate.json')
import sc, queues, fleet   # noqa: E402
S = json.load(open(os.environ['FLEET_STATE']))
npass = collections.Counter()
for tag, s in sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*')))):
    for k in s.get('done', []) + s.get('partial', []): npass[k] += 1
harvested = {'g11': ['elf-g11'], 'tpu-now': [], 'harvest': ['elf-g11', 'elf-c01', 'elf-c02', 'elf-c03', 'elf-c04', 'elf-c05']}[AT]
order = {}   # a kernel runs its puzzles in the order of its queue file
for f in ('L12', 'L3', 'L3ctl'):
    for i, it in enumerate(json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue_r3_%s.json' % f)))['items']): order[it['k']] = i
for n in harvested:
    sl = S['slots'][n]; ids = sorted(sl['ids'], key=lambda k: order.get(k, 0)); keep = len(ids) - int(round(UN * len(ids)))
    for k in ids[:keep]: npass[k] += 1
    print('simulated harvest of %s: %d passes, %d not started' % (n, keep, len(ids) - keep))
    sl['state'] = 'done'
if AT == 'harvest' and '--tpu-first' not in A: pass
for n in ('elf-t01',):   # the old tasks_tpu kernel: harvested before any slowcool TPU launch
    if S['slots'].get(n, {}).get('profile') == 'tasks_tpu': S['slots'][n]['state'] = 'done'
queues.slowcool_done = lambda count=False: dict(npass) if count else {k: 'sim' for k in npass}
_paths = queues.slowcool_paths
queues.slowcool_paths = lambda c: (_paths(c)[0], os.path.join(X, 'kaggle/slowcool/exclude.json'))
fleet.load_state = lambda: S
sc.copy = types.SimpleNamespace(deepcopy=lambda x: x)
n_run = [0]
if opt('--per'):   # another per_kernel for the TPU profile (text size of a smaller TPU kernel)
    _pc = sc.profile_cfg
    def _pc2(name=sc.PNAME):
        cfg, pc, src = _pc(name)
        if name == 'tasks_slowcool_tpu': pc['slowcool'] = dict(pc['slowcool'], per_kernel=int(opt('--per')))
        return cfg, pc, src
    sc.profile_cfg = _pc2


def run(profile, f, slots):
    print('--- %s <- %s' % (profile, '%s_%s.json' % (PRE, f) if f else 'its own queue file')); sys.stdout.flush()
    sc.cmd_dryrun(['--profile', profile, '--slots', str(slots)] + (['--queue', os.path.join(D, '%s_%s.json' % (PRE, f))] if f else []))
    for n in list(S['slots']):   # keep the reservation of the kernels just planned under names of their own
        if S['slots'][n].get('profile') == profile and S['slots'][n].get('state') == 'pushed' and 'pushed_at' in S['slots'][n] and n.count('_') == 0 \
                and S['slots'][n].get('tag') is None:
            n_run[0] += 1; S['slots']['dry%d_%s' % (n_run[0], n)] = S['slots'].pop(n)


if AT == 'g11':
    if opt('--g11', 'l12') == 'l12': run('tasks_slowcool_l12', 'L12', 1)   # g11 with the l12 engine keys reads the L12 file
    else: run('tasks_slowcool_gpu', None, 1)
elif AT == 'tpu-now':
    run('tasks_slowcool_tpu', 'tpu', 1)
else:
    if '--tpu-first' in A: run('tasks_slowcool_tpu', 'tpu', 1)
    if '--g11-l12' in A: run('tasks_slowcool_l12', 'L12', 1)
    run('tasks_slowcool_l12', 'L12', 2); run('tasks_slowcool_l3', 'L3', 2); run('tasks_slowcool_l3ctl', 'L3ctl', 1)
    if '--tpu-first' not in A: run('tasks_slowcool_tpu', 'tpu', 1)
