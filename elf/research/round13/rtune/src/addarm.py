# addarm.py JOBS NAME BIN SEEDS SECS SET "ARGS" : append jobs NAME_s<seed>_<id> for every puzzle of a set
#   SET: ctl (20 random-like), p20 (6 pure 20 Nov), pm (4 pure 141-143)
import sys, json
H = '/home/user/classy/elf/research/round13/rtune/'
jobs, name, b, seeds, secs, sset, args = sys.argv[1:8]
if sset == 'ctl': ins = [(r['k'][-4:], 'in/%s.txt' % r['k']) for r in json.load(open(H + 'control.json'))]
elif sset == 'p20': ins = [(k, 'in/p20_scored_%s.txt' % k) for k in ['0071', '0385', '0686', '0778', '0831', '0895']]
elif sset == 'pm': ins = [(k, 'in/pm_scored_%s.txt' % k) for k in ['0182', '0185', '0488', '0714']]
else: ins = [(k, 'in/scored_%s.txt' % k) for k in sset.split(',')]
L = []
for s in seeds.split(','):
    for k, f in ins: L.append('%s_s%s_%s|%s|%s|%s|%s|%s' % (name, s, k, b, args, f, s, secs))
open(H + jobs, 'a').write('\n'.join(L) + '\n'); print(len(L), 'jobs ->', jobs)
