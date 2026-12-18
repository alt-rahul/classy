# hw.py - hardware block, arms and slowcool summary of every downloaded kernel output (read-only).
import json, os, sys
D = sys.argv[1]
for fn in sorted(os.listdir(D)):
    if not fn.endswith('stats.json'): continue
    s = json.load(open(os.path.join(D, fn)))
    hw = s.get('hw', {})
    arms = s.get('arms', {})
    cpu = sum(a.get('cpu_s', 0) for a in arms.values())
    sc = s.get('slowcool')
    print(fn.split('__')[0], 'el %.2fh' % (s.get('elapsed_s', 0) / 3600), 'final', s.get('final'), 'workers', s.get('workers'),
          'gain', s.get('gain'), 'cpu %.1fh' % (cpu / 3600), 'sc' if sc else '', json.dumps(hw)[:600])
