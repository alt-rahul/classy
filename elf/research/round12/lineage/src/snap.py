# Snapshot the store programs of the picked puzzles (front.json) and write one P block (triwalk input) per puzzle to in/F_<pid>.txt.
import csv, json, os
R = '/home/user/classy/elf'; D = R + '/research/round12/lineage'
csv.field_size_limit(10**9)
pick = json.load(open(D + '/pick.json'))
P = {r['id']: r for r in csv.DictReader(open(R + '/data/puzzles.csv'))}
def pblock(pid, prog):
    p = P[pid]; sv = json.loads(p['starting_values']); t = json.loads(p['targets'])
    s = ['P', pid, str(len(sv))] + [str(x) for x in sv] + [str(len(t))] + [str(x) for x in t] + [p['value_limit'], p['registers'], str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'
if __name__ == '__main__':   # (run once, 7 Dec 14:40 UTC)
    if not os.path.exists(D + '/front.json'):
        st = json.load(open(R + '/store/best.json')); json.dump({pid: st[pid]['prog'] for pid in pick}, open(D + '/front.json', 'w'))
    front = json.load(open(D + '/front.json')); os.makedirs(D + '/in', exist_ok=True)
    for pid in pick: open(D + '/in/F_%s.txt' % pid, 'w').write(pblock(pid, front[pid]))
    print(len(pick), 'snapshots,', sum(len(v) for v in front.values()), 'instructions')
