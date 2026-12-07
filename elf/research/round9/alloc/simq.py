# read-only simulation of what the current config would put into the next TPU session and the next CPU kernel
import sys, random, collections
from lib import *
sys.path.insert(0, R + '/kaggle')
import queues
class Pz: pass
P = {}
for k, r in PZ.items():
    p = Pz(); p.id = k; p.targets = TG[k]; p.sv = json.loads(r['starting_values']); p.nreg = int(r['registers']); P[k] = p
st = json.load(open(R + '/store/best.json'))
s = json.load(open(R + '/store/kaggle_state.json'))
cfg = json.load(open(R + '/kaggle/fleet_config.json'))
def pc_of(name):
    pc = dict(cfg); pc.update(cfg['profiles'][name]); return pc
def show(tasks, cpu_h, label):
    # tasks run in list order; a session delivers about cpu_h CPU-hours
    used = 0.0; mix = collections.Counter(); arms = collections.Counter(); n = 0
    for t in tasks:
        if used >= cpu_h * 3600: break
        used += t['secs']; n += 1
        mix[pclass(t['k'])] += t['secs']; arms['%s@%s' % (t['e'], t['q'].split('_')[0] if t['q'].startswith('replay') else t['q'])] += t['secs']
    print('%s: %d tasks planned, first %.0f CPU-h = %d tasks' % (label, len(tasks), used / 3600, n))
    print('   CPU-h by class:', {a: round(b / 3600, 1) for a, b in mix.items()})
    print('   CPU-h by arm:  ', {a: round(b / 3600, 1) for a, b in sorted(arms.items())})
pc = pc_of('tasks_tpu')
tasks, progs, lins, fu = queues.build_portfolio(pc, s, st, P, set(), set(), float(pc['budget_s']), int(pc['auto_workers']), random.Random(1))
show(tasks, 400, 'TPU session, current config (cut at ~2 h, 400 CPU-h)')
# second session: assume B1 done and each close lineage tried once
pc2 = dict(pc); pc2['portfolio'] = [p for p in pc['portfolio'] if p['name'] != 'R']
tasks, progs, lins, fu = queues.build_portfolio(pc2, s, st, P, set(), set(), float(pc['budget_s']), int(pc['auto_workers']), random.Random(1))
show(tasks, 400, 'TPU session without the B1 part')
show(tasks, 1600, 'same list, first 1,600 CPU-h (four sessions if nothing changed in between)')
pc = pc_of('tasks')
for seed in (1, 2):
    tasks, progs, lins, fu = queues.build_tasks(pc, s, st, P, set(), set(), float(pc['budget_s']), random.Random(seed))
    show(tasks, 44, 'CPU kernel (4 cores x 11 h), seed %d' % seed)
