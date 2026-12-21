"""Plan check: python3 research/round16/r8fresh/scripts/plan.py X/elf research/round16/r8fresh [N_KERNELS]
Replays queues.build_slowcool's choice for N kernels launched one after another (extract store, state and passes),
and the planned hours of each kernel by runner.sc_plan under the p16 profile."""
import sys, os, json, glob, collections
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'kaggle')); sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
import runner, sc   # noqa: E402
X, OUT = sys.argv[1], sys.argv[2]; NK = int(sys.argv[3]) if len(sys.argv) > 3 else 4
prof = json.load(open(os.path.join(OUT, 'profile_tasks_slowcool_p16.json')))['tasks_slowcool_p16']; e = prof['engines'][0]
items = json.load(open(os.path.join(OUT, os.path.basename(prof['slowcool']['queue_file']))))['items']
st = json.load(open(os.path.join(X, 'store/best.json'))); state = json.load(open(os.path.join(X, 'store/kaggle_state_teammate.json')))
ex = json.load(open(os.path.join(X, 'kaggle/slowcool/exclude.json'))); manual = set(ex.get('manual', [])); allx = manual | set(ex.get('fleongg_tried', [])) | set(ex.get('fleongg_credited', []))
held = set(k for sl in state['slots'].values() if sl.get('state') in ('pushed', 'queued', 'running') and 'slowcool' in (sl.get('engines') or []) for k in sl.get('ids') or [])
npass = collections.Counter()
for tag, s in sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*')))):
    for k in s.get('done', []) + s.get('partial', []): npass[k] += 1
assert len(set(it['k'] for it in items)) == len(items), 'duplicates'
assert e['seeds_first'] is None and e['gate_above'] is None, 'gate must be off'
per, w, T = int(prof['slowcool']['per_kernel']), int(prof['workers']), float(e['cool_s_max'])
budget = float(prof['budget_s']) - float(e['end_margin_s'])
print('profile: seeds %d keep %d cut %g T %g s gate %s/%s per_kernel %d workers %d budget %g s (hard stop at %.2f h)' % (e['seeds'], e['keep'], e['cut'], T, e['seeds_first'], e['gate_above'], per, w, prof['budget_s'], budget / 3600))
tot = 0
for n in range(1, NK + 1):
    el = [it for it in items if it['k'] not in held and it['k'] not in (manual if it.get('fleongg_ok') else allx) and npass[it['k']] < it['max_passes'] and len(it['start']) > st[it['k']]['len']][:per]
    held |= set(it['k'] for it in el)
    for fin, rep, nm in ((40, 60, 'default estimates'), (60, 330, 'slow end steps')):
        hrs = runner.sc_plan(len(el), T, w, e['seeds'], e['keep'], e['cut'], fin, rep) / 3600
        if nm == 'default estimates': main = hrs
        else: slow = hrs
    cpu = len(el) * (e['seeds'] * (e['cut'] * T + 40) + e['keep'] * ((1 - e['cut']) * T + 60)) / 3600; tot += cpu
    print('kernel %d: %d tasks %s | groups %s | planned %.2f h (%.2f h with slow end steps) of %.2f h | about %.1f CPU-h' % (
        n, len(el), ','.join(it['k'][7:] for it in el), ''.join(it['group'][0] for it in el), main, slow, budget / 3600, cpu))
print('total about %.0f CPU-h; items left in the file after %d kernels: %s' % (tot, NK, ','.join(it['k'][7:] for it in items if it['k'] not in held)))
