"""Extract every strict improvement of every puzzle from the git history of store/best.json (read-only git show).

Output runs/history.jsonl: one line per (puzzle, old program, new program) consecutive pair where new is shorter:
  {"k": id, "rev_old": .., "rev_new": .., "t_new": iso, "old": prog, "new": prog, "lo": len, "ln": len, "tag": tag}
Run with nice; ~222 store versions.
"""
import json, subprocess, sys, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
OUT = os.path.join(os.path.dirname(__file__), '..', 'runs', 'history.jsonl')


def main():
    revs = subprocess.run(['git', '-C', ROOT, 'log', '--reverse', '--format=%h %aI', '--', 'store/best.json'],
                          capture_output=True, text=True, check=True).stdout.split('\n')
    revs = [r.split() for r in revs if r.strip()]
    prev = {}
    n = 0
    with open(OUT, 'w') as f:
        for i, (h, t) in enumerate(revs):
            try:
                s = subprocess.run(['git', '-C', ROOT, 'show', h + ':elf/store/best.json'], capture_output=True, text=True,
                                   check=True).stdout
                st = json.loads(s)
            except Exception as e:
                print('skip', h, e, file=sys.stderr)
                continue
            for k, rec in st.items():
                p = prev.get(k)
                if p is not None and rec['len'] < p[1]['len']:
                    f.write(json.dumps({'k': k, 'rev_old': p[0], 'rev_new': h, 't_new': t, 'old': p[1]['prog'],
                                        'new': rec['prog'], 'lo': p[1]['len'], 'ln': rec['len'],
                                        'tag': rec.get('tag', '')}, separators=(',', ':')) + '\n')
                    n += 1
                if p is None or rec['len'] != p[1]['len'] or rec['prog'] != p[1]['prog']:
                    prev[k] = (h, rec)
            if i % 20 == 0:
                print(i, h, t, n, file=sys.stderr, flush=True)
    print('pairs', n)


if __name__ == '__main__':
    main()
