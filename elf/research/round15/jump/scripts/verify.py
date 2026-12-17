# parse engine out.txt files (R <id> <start> <len> + lines "op a b d"), validate with common.check, compare with stores
import sys, json
sys.path.insert(0, 'src'); import common
D = 'research/round15/jump/'
P = {p.id: p for p in common.load_puzzles()}
old = json.load(open(D + 'data/store_before.json')); new = json.load(open(D + 'data/store_after.json')); cur = common.load_store()
found = {}
for fn in sys.argv[1:]:
    L = open(fn).read().split('\n'); i = 0
    while i < len(L):
        t = L[i].split()
        if t and t[0] == 'R':
            k, s, n = t[1], int(t[2]), int(t[3]); prog = []
            for l in L[i + 1:i + 1 + n]:
                op, a, b, d = l.split(); prog.append([op, int(a), int(b), int(d)])
            err = common.check(P[k], prog)
            print(fn.split('/')[-2], k, 'start', s, 'end', n, 'valid' if err is None else 'INVALID ' + str(err), '| public before jump', old[k]['len'], '| after jump', new[k]['len'], '| store now', cur[k]['len'])
            if err is None and n < cur[k]['len'] and n < found.get(k, {'len': 10**9})['len']: found[k] = {'len': n, 'prog': prog, 'tag': 'r15jump:slowcool(fleongg engine)'}
            i += n
        i += 1
if found:
    json.dump(found, open(D + 'bench/found.json', 'w'), separators=(',', ':')); print('shorter than the current store:', {k: v['len'] for k, v in found.items()})
