"""Standalone tests of package/kaggle/engines/vsa/vsa_elf.py as built in runs/pkgbin/ (elf protocol, as runner.py calls it)."""
import json, os, subprocess, sys, time
ROOT = '/home/user/classy/elf'
sys.path.insert(0, ROOT + '/src'); sys.path.insert(0, ROOT + '/kaggle')
from common import load_puzzles, check
from runner import enc_elf, parse_elf
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = D + '/runs/pkgbin/vsa'
P = {p.id: p for p in load_puzzles()}
st = json.load(open(ROOT + '/store/best.json'))
C = json.load(open(ROOT + '/research/round19/moves/data/controls.json'))['controls']
old0102 = [c for c in C if c['puzzle'] == 'scored_0102' and c['cls'] == 'A'][0]['old_prog']


def run(name, pid, prog, T, extra=(), expect=None):
    p = P[pid]; t0 = time.time()
    r = subprocess.run(['nice', '-n', '10', EXE, '--time', str(T), '--seed', '7'] + list(extra), input=enc_elf(p, prog),
                       capture_output=True, text=True, timeout=T * 2 + 120)
    res = parse_elf(r.stdout)
    q = res.get(pid)
    ok = r.returncode == 0 and 'Traceback' not in r.stderr
    if q is not None: ok &= check(p, q) is None and len(q) < len(prog)
    if expect == 'find': ok &= q is not None
    if expect == 'none': ok &= q is None and r.stdout.strip() == ''
    print('%-12s %s rc %d wall %.0f s | out %s | %s' % (name, 'PASS' if ok else 'FAIL', r.returncode, time.time() - t0,
          (len(q) if q else '-'), r.stderr.strip()[-300:]))
    return ok


oks = []
oks.append(run('stale0102', 'scored_0102', old0102, 30, expect='find'))
bad = [list(x) for x in st['scored_0634']['prog']]; bad[0][0] = '*' if bad[0][0] != '*' else '+'
oks.append(run('invalid', 'scored_0634', bad, 10, expect='none'))
oks.append(run('toolarge', 'scored_0217', st['scored_0217']['prog'], 10, ['--maxw', '3'], expect='none'))
oks.append(run('record', 'scored_0217', st['scored_0217']['prog'], 30, ['--sched', '20', '--sched_share', '0.1'], expect='none'))
print('ALL PASS' if all(oks) else 'SOME FAIL')
