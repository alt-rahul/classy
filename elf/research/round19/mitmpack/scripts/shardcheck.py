"""Which puzzles would a mitmwalk kernel get if launched now? Read-only (no Kaggle call, no state write).
Replicates fleet.launch()'s busy set (puzzles held by running kernels, or by kernels pushed < 15 min ago) and runs
fleet.choose_lever_shard on mitmwalk_a / mitmwalk_b. A shard shorter than 20 means another kernel holds some of the
puzzles (e.g. a gpudeep scan or walk on the same random-like records): wait until it is harvested, or the kernel
spends 11 h on fewer puzzles.
usage: [FLEET_CONFIG=... FLEET_STATE=...] python3 -B shardcheck.py"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.abspath(os.path.join(HERE, '..'))
ROOT = os.path.abspath(os.path.join(PACK, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'kaggle'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import fleet, queues  # noqa: E402
from common import load_store  # noqa: E402

cfg = fleet.load_cfg()
prof = json.load(open(os.path.join(PACK, 'profile_mitmwalk.json')))['profiles']
for k, v in prof.items():
    cfg.setdefault('profiles', {}).setdefault(k, v)
s = fleet.load_state()
st = load_store()
busy, holders = set(), {}
for name, sl in s['slots'].items():
    if sl.get('state') in ('running', 'pushed', 'queued'):
        if sl.get('state') != 'running' and time.time() - sl.get('pushed_at', time.time()) > 900:
            continue
        if 'busy_h' in sl:
            h = {k for k, x in sl['busy_h'].items() if k in st and queues.phash(st[k]['prog']) == x}
        else:
            h = set(sl.get('ids', []))
        busy |= h
        for k in h:
            holders.setdefault(k, []).append(name)
for name in ('mitmwalk_a', 'mitmwalk_b'):
    pc = fleet.profile_cfg(cfg, name)
    lists = []
    for f in pc['id_lists']:
        lists.append(f if os.path.exists(os.path.join(ROOT, f)) else
                     os.path.relpath(os.path.join(PACK, 'package', f), ROOT))
    pc['id_lists'] = lists
    want = []
    for f in lists:
        want += [x.strip() for x in open(os.path.join(ROOT, f)).read().split(',') if x.strip()]
    got = fleet.choose_lever_shard(pc, s, st, int(pc['puzzles_per_kernel']), busy)
    done = fleet.lever_done(pc, s)
    print('%s: would launch with %d of %d puzzles (list %s)' % (name, len(got), len(want), lists[0]))
    for k in want:
        if k not in got:
            why = 'held by ' + ','.join(holders[k]) if k in holders else ('finished (lever_done)' if k in done else '?')
            print('   missing %s: %s' % (k, why))
