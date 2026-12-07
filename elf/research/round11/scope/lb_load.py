# Loads the third-party leaderboard history (mahdiseddigh, CC0; analysis only). Run with python3 -I.
import csv, sys, datetime as dt, collections
PATH = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/lbh/leaderboard_history.csv'
def load(path=PATH):
    snaps = collections.defaultdict(list)
    with open(path, newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            try: s = float(r['Score'])
            except ValueError: continue
            t = dt.datetime.strptime(r['snapshot_timestamp'].replace(' UTC', ''), '%Y-%m-%d %H:%M:%S')
            snaps[t].append((s, r['TeamId'], r['TeamName'], int(r['SubmissionCount'] or 0), r['LastSubmissionDate']))
    for t in snaps: snaps[t].sort()
    return dict(sorted(snaps.items()))
if __name__ == '__main__':
    sn = load()
    print(len(sn), 'snapshots', min(sn), max(sn))
    last = None
    for t, rows in sn.items():
        if last is None or (t - last).total_seconds() > 20 * 3600:
            n = len(rows); sc = [r[0] for r in rows]
            g = 10 + int(0.002 * n)  # gold: top 10 + 0.2%
            print(t.strftime('%m-%d %H:%M'), n, *[int(sc[i - 1]) for i in (1, 3, 5, 10, g, 20, 30, 50, 100)], 'silver', int(sc[int(0.05 * n) - 1]), 'bronze', int(sc[int(0.10 * n) - 1]))
            last = t
