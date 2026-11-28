"""Merge R5 feature tables of several builds (first directory wins per (set, cell, molecule)).

    python scripts/merge_feature_tables.py FAST_DIR OUT_DIR SHARD_DIR [SHARD_DIR ...]
"""
import sys, shutil, numpy as np, pandas as pd
from pathlib import Path
fast = Path(sys.argv[1]); out = Path(sys.argv[2]); shards = [Path(x) for x in sys.argv[3:]]
out.mkdir(parents=True, exist_ok=True)
stems = sorted({p.stem for d in [fast, *shards] for p in d.glob('*__*.parquet') if not p.stem.endswith('__pools')})
for st in stems:
    parts = []
    seen = set()
    for d in [fast, *shards]:
        p = d / f'{st}.parquet'
        if not p.exists():
            continue
        t = pd.read_parquet(p)
        key = t['set'].astype(str) + '|' + t['cell'].astype(str) + '|' + t['molecule_id'].astype(str)
        t = t[~key.isin(seen)]
        seen |= set(key)
        parts.append(t)
    cols = list(parts[0].columns)
    for t in parts[1:]:
        cols += [c for c in t.columns if c not in cols]
    df = pd.concat([t.reindex(columns=cols) for t in parts], ignore_index=True)
    df.to_parquet(out / f'{st}.parquet', index=False)
    print(st, len(df), df['molecule_id'].nunique())
k = fast / '_keys.parquet'
if k.exists():
    shutil.copy(k, out / '_keys.parquet')
