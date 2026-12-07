"""Validate a fetched submission: python scripts/validate_submission.py OUT_DIR [REF_DIR]

Checks rows / ids / columns vs data/raw/sample_submission.csv, 1-25 ";"-separated guesses, no NaN or empty entry,
no duplicate InChIKey14 within a list; with REF_DIR, counts changed lists and rank-1 changes vs that output.
"""
import sys
from collections import Counter
from pathlib import Path
import pandas as pd
from rdkit import Chem, RDLogger
RDLogger.DisableLog("rdApp.*")
SAMPLE = Path("/home/user/classy/enveda/data/raw/sample_submission.csv")
_ik = {}
def ik14(s):
    if s not in _ik:
        m = Chem.MolFromSmiles(s)
        _ik[s] = Chem.MolToInchiKey(m)[:14] if m is not None else "BAD:" + s
    return _ik[s]
def lists(p):
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    return df, {m: x.split(";") for m, x in zip(df.molecule_id, df.smiles)}
d = Path(sys.argv[1])
raw = pd.read_csv(d / "submission.csv", dtype=str)
samp = pd.read_csv(SAMPLE, dtype=str)
assert list(raw.columns) == list(samp.columns), f"columns {list(raw.columns)} vs {list(samp.columns)}"
assert len(raw) == len(samp) and set(raw.molecule_id) == set(samp.molecule_id), "rows / ids vs sample"
assert raw.smiles.notna().all() and raw.molecule_id.notna().all(), "NaN"
_, sub = lists(d / "submission.csv")
assert all(all(t.strip() for t in v) for v in sub.values()), "empty entry"
assert all(1 <= len(v) <= 25 for v in sub.values()), "1..25 guesses"
bad = sum(1 for v in sub.values() for t in v if ik14(t).startswith("BAD:"))
dup = [m for m, v in sub.items() if len({ik14(t) for t in v}) != len(v)]
assert not dup, f"duplicate metric keys in {len(dup)} lists, e.g. {dup[:3]}"
print(f"{d.name}: OK rows {len(raw)}, guesses {Counter(len(v) for v in sub.values()).most_common(3)}, unparsable {bad}")
if len(sys.argv) > 2:
    _, ref = lists(Path(sys.argv[2]) / "submission.csv")
    ch = [m for m in sub if sub[m] != ref.get(m)]
    r1 = [m for m in sub if sub[m][0] != ref.get(m, [None])[0]]
    print(f"vs {Path(sys.argv[2]).name}: lists changed {len(ch)}, rank 1 changed {len(r1)}")
