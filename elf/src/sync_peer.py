"""Merge the store of a peer session (another branch of this repo) into the local store.

Two controller sessions share work through git (8 Dec 2026): this session (user's Kaggle account) and a teammate
controller session (teammate's Kaggle account). Each pushes its own branch with elf/store/best.json; each runs this
hourly on the other's branch. Every program is re-validated by common.offer and only strictly shorter ones enter.
Usage: python3 src/sync_peer.py <peer-branch> [--dry]
"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, load_puzzles, load_store, save_store, offer


def git(*a, **kw):
    return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, text=True, **kw)


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    br, dry = sys.argv[1], '--dry' in sys.argv
    for i in range(4):
        r = git('fetch', 'origin', br)
        if r.returncode == 0: break
        time.sleep(2 ** (i + 1))
    else:
        print('fetch failed:', r.stderr.strip()[-300:]); sys.exit(2)
    r = git('show', 'FETCH_HEAD:elf/store/best.json')
    if r.returncode != 0:
        print('no store on', br, r.stderr.strip()[-200:]); sys.exit(0)
    peer = json.loads(r.stdout)
    P = {p.id: p for p in load_puzzles()}
    st = load_store(); before = sum(v['len'] for v in st.values())
    n = 0
    for k, rec in peer.items():
        if k in P and isinstance(rec, dict) and isinstance(rec.get('prog'), list):
            tag = rec.get('tag') or ''
            if offer(st, P[k], rec['prog'], tag if tag.startswith('peer') else 'peer:%s:%s' % (br, tag)):
                n += 1
    after = sum(v['len'] for v in st.values())
    print('%s peer %s: %d puzzles improved, store %d -> %d%s' % (time.strftime('%FT%TZ', time.gmtime()), br, n, before,
                                                               after, ' (dry)' if dry else ''))
    if n and not dry:
        save_store(st)


if __name__ == '__main__':
    main()
