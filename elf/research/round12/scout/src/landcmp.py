"""Same-input comparison for register fitting: run our regwall scheduler (research/round12/regwall/land48_bin, mode super,
no spares = plain order + recipe annealing) on a steps JSON, report peak and time. Read-only use of regwall; writes nothing.
usage: python3 landcmp.py PID STEPS.json SECS [SEED]"""
import json, subprocess, sys, time, resource
sys.path.insert(0, '/home/user/classy/elf/src'); sys.path.insert(0, '/home/user/classy/elf/research/round12/regwall')
import common
from land import peak_of, check_steps
pid, f, secs = sys.argv[1], sys.argv[2], sys.argv[3]; seed = sys.argv[4] if len(sys.argv) > 4 else '1'
P = {p.id: p for p in common.load_puzzles()}; p = P[pid]
d = json.load(open(f)); steps = [tuple(s) for s in (d[pid] if isinstance(d, dict) else d)]
check_steps(p, steps)
T = [t for t in p.targets if t not in set(p.sv)]
lines = ['%d %d %d %d' % (p.limit, len(p.sv), len(T), len(steps)), ' '.join(map(str, p.sv)), ' '.join(map(str, T)), str(len(steps))]
lines += ['%d %s %d %d' % (v, op, x, y) for v, op, x, y in steps]
print(pid, len(steps), 'input peak', peak_of(p.sv, steps), flush=True)
r0 = resource.getrusage(resource.RUSAGE_CHILDREN); t0 = time.time()
res = subprocess.run(['/home/user/classy/elf/research/round12/regwall/land48_bin', '--mode', 'super', '--spares', '0', '--secs', secs,
                      '--seed', seed, '--log', '1'], input='\n'.join(lines) + '\n', capture_output=True, text=True)
r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
print('rc', res.returncode, 'cpu %.1f wall %.1f' % (r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, time.time() - t0))
for ln in res.stderr.strip().split('\n'):
    if 'NEW BEST' in ln or ln.startswith('round') or 'done' in ln: print('  ' + ln.strip()[:200])
print('RESULT', res.stdout.split('\n')[0])
