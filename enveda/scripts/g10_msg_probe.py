"""G10: two src0 board probes that count public correct leaders that are / are not MassSpecGym-train structures
(docs/G10_MSG_PROBE.md).

Base: the plain src-free reference ``casmi26-0527-swap-fix-src0-fast`` (scripts/make_fast.py arm swap-fix-src0-fast,
submitted on 12-09 as the reference), cell for cell. Two cells are added, nothing else changes:

1. ``g10-probe`` (the last cell, after the W10 dedup and the V66AG proof): on lists with no library match
   (library_max < 0.825, the swap cell's guard), where the rank-1 SMILES is (arm msgtrain) / is not (arm msgother) a
   MassSpecGym train-fold structure, a dummy (methane) goes to rank 1, the list shifts down and the 26th entry is
   dropped. A dummy can only lose, so the public delta counts the public correct leaders in the probed set
   (0.5 / N each, plus a small correction for truths at ranks 2-25). Any error raises.
2. ``g10-preflight`` right before the W19 gate: one ``if not RUN_PIPELINE:`` statement (inert in the scoring rerun).
   In the fast commit it checks on Kaggle that the key table is mounted with its pinned sha256 and fold counts.

The key table is G9's ``splits/g9_msg_ik14.csv.gz`` (one row per MassSpecGym InChIKey14: fold, metric key), shipped
as our private dataset ``casmi-g10-msg``. Membership is G9's rule (docs/G9_GLICE_VOTE.md 1.4).

Commands::

    python scripts/g10_msg_probe.py notebook --arm ARM|all
    python scripts/g10_msg_probe.py smoke --arm ARM|all       # rerun proof, src0 scan, local cell runs (stubs)
    python scripts/g10_msg_probe.py bank [--json OUT]         # the probe cell on bank-np / bank v1 reference lists
    python scripts/g10_msg_probe.py dataset                   # private dataset casmi-g10-msg (the key table)
    python scripts/g10_msg_probe.py cpu-push --arm ARM|all    # CPU copy, no GPU lease
    python scripts/g10_msg_probe.py cpu-wait|cpu-fetch --arm ARM
    python scripts/g10_msg_probe.py push --arm ARM [--wait --fetch] [--min-gpu-h 0.3]
    python scripts/g10_msg_probe.py wait|fetch|requeue --arm ARM

Arms: swap-fix-src0-probe-msgtrain (P1), swap-fix-src0-probe-msgother (P2). No pc_src_mask / src_mask, no NIST data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import kaggle_common as kc  # noqa: E402
import make_fast as mf  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_src0 as m0  # noqa: E402

OUT_DIR = ROOT / "dist" / "kaggle" / "g10"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
LOG_DIR = ROOT / "logs" / "g10"
AGENT = "g10-probe"
REF_ARM = "swap-fix-src0-fast"
REF_NB = mf.OUT_DIR / "casmi26-0527-swap-fix-src0-fast.ipynb"   # the reference as pushed (v1) and submitted
MSG_TABLE = ROOT / "splits" / "g9_msg_ik14.csv.gz"   # G9's file, uploaded as is
MSG_GZ_SHA256 = "2cba62307a8f5ae40942ec1e684f7537e68219da1fa3fdd7af246f5192904858"
# Kaggle stores an uploaded .gz decompressed (dataset casmi-g10-msg v1 lists g9_msg_ik14.csv, 1,548,457 bytes; the
# first CPU checks failed on the .gz name): the kernels read and pin the decompressed CSV = gunzip(MSG_TABLE).
MSG_NAME = "g9_msg_ik14.csv"
MSG_SHA256 = "cb8e2b31688816f9eb1d69e0b1f863cec889ecdc4eb0855d0522a890d0061c16"
MSG_FOLDS = {"train": 22746, "val": 3185, "test": 2998}
DATASET = "casmi-g10-msg"
PROBE_ID, PRE_ID = "g10-probe", "g10-preflight"

ARMS = {
    "swap-fix-src0-probe-msgtrain": {
        "probe": "msgtrain", "slug": "casmi26-0527-swap-fix-src0-probe-msgtrain",
        "title": "CASMI26 0527 swap fix src0 probe msgtrain",
        "cpu_slug": "g10-probe-cpu-msgtrain", "cpu_title": "G10 probe cpu msgtrain",
        "config": "g10_probe_msgtrain_src0",
        "message": "DIAGNOSTIC PROBE P1, not a final: plain src0 reference (swap-fix-src0-fast) + methane at rank 1 on "
                   "non-library lists whose leader is a MassSpecGym-train structure (counts public correct leaders)"},
    "swap-fix-src0-probe-msgother": {
        "probe": "msgother", "slug": "casmi26-0527-swap-fix-src0-probe-msgother",
        "title": "CASMI26 0527 swap fix src0 probe msgother",
        "cpu_slug": "g10-probe-cpu-msgother", "cpu_title": "G10 probe cpu msgother",
        "config": "g10_probe_msgother_src0",
        "message": "DIAGNOSTIC PROBE P2, not a final: plain src0 reference (swap-fix-src0-fast) + methane at rank 1 on "
                   "non-library lists whose leader is NOT a MassSpecGym-train structure (counts public correct leaders)"},
}
OWN = {a["slug"] for a in ARMS.values()} | {a["cpu_slug"] for a in ARMS.values()}

PRE_CELL = r'''
# ===== ours (G10, scripts/g10_msg_probe.py): probe preflight (fast commit only) =====
# Inert when RUN_PIPELINE (the scoring rerun and a smoke commit skip it). In a fast commit it shows on Kaggle that the
# MassSpecGym key table read by the last cell (g10-probe) is mounted, with its pinned sha256 and fold counts. Any
# failure raises, so the fast commit ends ERROR and the version is not used.
if not RUN_PIPELINE:
    import hashlib as _g10p_hl
    from pathlib import Path as _g10p_path
    import pandas as _g10p_pd
    _g10p_hits = sorted(_g10p_path('/kaggle/input').rglob('__NAME__'), key=lambda p: (len(str(p)), str(p)))
    _g10p_ok = [p for p in _g10p_hits if _g10p_hl.sha256(p.read_bytes()).hexdigest() == '__SHA__']
    assert _g10p_ok, ('G10 preflight: key table missing or wrong sha256', [str(p) for p in _g10p_hits])
    _g10p_t = _g10p_pd.read_csv(_g10p_ok[0], dtype=str, keep_default_na=False)
    _g10p_n = {str(k): int(v) for k, v in _g10p_t.fold.value_counts().items()}
    assert _g10p_n == __FOLDS__, ('G10 preflight: fold counts', _g10p_n)
    print(f'[g10] probe preflight ok: {_g10p_ok[0]} sha256 __SHA16__, {len(_g10p_t)} structures, folds {_g10p_n}; '
          f'the last cell probes arm __ARM__ in the scoring rerun', flush=True)
'''

PROBE_CELL = r'''
# ===== ours (G10, scripts/g10_msg_probe.py): MassSpecGym-train board probe (a diagnostic, never a final) =====
# Runs last, on the final submission.csv (after the W10 dedup and the V66AG proof). It touches only lists with no
# library match (library_max < 0.825 over frozen_candidate_evidence and LIB_MAX: the swap cell's library guard, where
# the GLACIER / ICEBERG levers act). Arm 'msgtrain' (P1): lists whose rank-1 SMILES is a MassSpecGym train-fold
# structure; arm 'msgother' (P2): the other non-library lists. There a dummy (methane; the first of G10_DUMMIES whose
# metric key is not listed yet) goes to rank 1, the list shifts down one place and a 26th entry is dropped. Every
# other list stays byte-identical. Structure match (docs/G9_GLICE_VOTE.md 1.4): the official metric key (stereo
# removed, RDKit canonical tautomer, InChIKey first block) is a train InChIKey14 or a train metric key, or the plain
# InChIKey first block is a train InChIKey14; table g9_msg_ik14.csv (our private dataset, sha256 pinned). A dummy
# can only lose: a correct leader in the probed set costs 0.5 / N, a truth at rank r costs 1/r - 1/(r+1). Any failure
# raises, so a broken probe can never read as "no correct leader in the set".
G10_ARM = '__ARM__'
G10_LIB_TAU = 0.825
G10_MSG_NAME = '__NAME__'
G10_MSG_SHA256 = '__SHA__'
G10_MSG_FOLDS = __FOLDS__
G10_DUMMIES = ('C', '[He]', '[Ne]', '[Ar]')


def _g10_table(inp='/kaggle/input'):
    """The train fold's InChIKey14 and metric-key sets from the pinned table."""
    import hashlib
    from pathlib import Path
    import pandas as pd
    hits = sorted(Path(inp).rglob(G10_MSG_NAME), key=lambda p: (len(str(p)), str(p)))
    ok = [p for p in hits if hashlib.sha256(p.read_bytes()).hexdigest() == G10_MSG_SHA256]
    assert ok, ('G10: key table missing or wrong sha256', [str(p) for p in hits])
    t = pd.read_csv(ok[0], dtype=str, keep_default_na=False)
    n = {str(k): int(v) for k, v in t.fold.value_counts().items()}
    assert n == G10_MSG_FOLDS, ('G10: fold counts', n)
    tr = t[t.fold == 'train']
    ik, mk = set(tr.ik14), {k for k in tr.mkey if k}
    assert len(ik) == G10_MSG_FOLDS['train'] and len(mk) > 0.9 * len(ik), (len(ik), len(mk))
    return ik, mk, str(ok[0])


def _g10_keyer():
    """keys(smiles) -> (official metric key, plain InChIKey first block), None where RDKit fails; comp(smiles) ->
    heavy-atom composition (the official metric's gate: only a guess with the same composition can share a key)."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    taut = rdMolStandardize.TautomerEnumerator()
    kc, cc = {}, {}

    def mol(s):
        try:
            return Chem.MolFromSmiles(s)
        except Exception:
            return None

    def comp(s):
        if s not in cc:
            m, c = mol(s), {}
            if m is not None:
                for a in m.GetAtoms():
                    if a.GetSymbol() != 'H':
                        c[a.GetSymbol()] = c.get(a.GetSymbol(), 0) + 1
            cc[s] = tuple(sorted(c.items())) if m is not None else None
        return cc[s]

    def keys(s):
        if s not in kc:
            mk = pk = None
            m = mol(s)
            if m is not None:
                try:
                    pk = Chem.MolToInchiKey(m)[:14] or None
                except Exception:
                    pk = None
                try:
                    m2 = Chem.Mol(m)
                    Chem.RemoveStereochemistry(m2)
                    mk = Chem.MolToInchiKey(taut.Canonicalize(m2))[:14] or None
                except Exception:
                    mk = None
            kc[s] = (mk, pk)
        return kc[s]
    return keys, comp


def _g10_in_train(s, keys, ik, mk):
    k, p = keys(s)
    return bool((k is not None and (k in ik or k in mk)) or (p is not None and p in ik))


def _g10_libmax(work, extra=None):
    """= the swap cell's _c2_libmax: frozen_candidate_evidence library_max per molecule, max with LIB_MAX."""
    import os
    import pandas as pd
    ev = pd.read_parquet(os.path.join(work, 'frozen_candidate_evidence.parquet'), columns=['molecule_id', 'library_max'])
    lm = {str(k): float(v) for k, v in ev.groupby('molecule_id')['library_max'].max().items()}
    if isinstance(extra, dict):
        for k, v in extra.items():
            if v is not None:
                lm[str(k)] = max(lm.get(str(k), 0.0), float(v))
    return lm


def _g10_probe(work='/kaggle/working', inp='/kaggle/input', arm=None, lib_extra=None):
    import json, os, time
    import pandas as pd
    t0 = time.time()
    arm = arm or G10_ARM
    assert arm in ('msgtrain', 'msgother'), arm
    ik, mk, table = _g10_table(inp)
    keys, comp = _g10_keyer()
    lm = _g10_libmax(work, lib_extra)
    dk = [(keys(d)[0], comp(d)) for d in G10_DUMMIES]
    assert all(k[0] and k[1] for k in dk) and len({k[0] for k in dk}) == len(dk), dk
    assert not any(_g10_in_train(d, keys, ik, mk) for d in G10_DUMMIES), 'a dummy is a MassSpecGym structure'
    path = os.path.join(work, 'submission.csv')
    sub = pd.read_csv(path, dtype=str, keep_default_na=False)
    assert list(sub.columns) == ['molecule_id', 'smiles'] and len(sub) > 0, list(sub.columns)
    assert not sub.molecule_id.duplicated().any(), 'duplicate molecule_id'
    st = dict(arm=arm, lists=len(sub), library=0, nonlib=0, nonlib_train=0, nonlib_other=0, rank1_unkeyed=0,
              fired=0, fired_len25=0, fired_unparsable_entries=0, dummy_not_methane=0)
    new, fired = [], {}
    for m, x in zip(sub.molecule_id.astype(str), sub.smiles.astype(str)):
        L = [t.strip() for t in x.split(';') if t.strip()]
        assert 1 <= len(L) <= 25, (m, len(L))
        if lm.get(m, 0.0) >= G10_LIB_TAU:
            st['library'] += 1
            new.append(x)
            continue
        st['nonlib'] += 1
        tr = _g10_in_train(L[0], keys, ik, mk)
        st['rank1_unkeyed'] += keys(L[0])[0] is None
        st['nonlib_train' if tr else 'nonlib_other'] += 1
        if tr != (arm == 'msgtrain'):
            new.append(x)
            continue
        cc = [comp(t) for t in L]
        st['fired_unparsable_entries'] += sum(c is None for c in cc)
        dummy = None
        for d, (dkey, dcomp) in zip(G10_DUMMIES, dk):
            if d not in L and not any(c == dcomp and keys(t)[0] == dkey for t, c in zip(L, cc)):
                dummy = d
                break
        assert dummy is not None, ('no free dummy', m)
        out = [dummy] + L[:24]
        assert len(out) == min(25, len(L) + 1) and len(set(out)) == len(out), (m, len(out))
        st['fired'] += 1
        st['fired_len25'] += len(out) == 25
        st['dummy_not_methane'] += dummy != 'C'
        fired[m] = (L, out)
        new.append(';'.join(out))
    res = sub.assign(smiles=new)
    assert len(res) == len(sub) and (res.molecule_id == sub.molecule_id).all()
    for m, a, b in zip(sub.molecule_id.astype(str), sub.smiles, res.smiles):
        g = [t for t in b.split(';') if t.strip()]
        assert 1 <= len(g) <= 25, (m, len(g))
        st['rows_len25'] = st.get('rows_len25', 0) + (len(g) == 25)
        if m in fired:
            L, out = fired[m]
            assert b.split(';') == out and g[1:] == L[:24] and g[0] in G10_DUMMIES and len(set(g)) == len(g), m
        else:
            assert a == b, m
    tmp = path + '.g10_tmp'
    res.to_csv(tmp, index=False)
    chk = pd.read_csv(tmp, dtype=str, keep_default_na=False)
    assert chk.molecule_id.tolist() == res.molecule_id.tolist() and chk.smiles.tolist() == res.smiles.tolist()
    os.replace(tmp, path)
    st.update(table=table, train_ik14=len(ik), train_mkeys=len(mk), seconds=round(time.time() - t0, 1),
              fired_ids=sorted(fired))
    with open(os.path.join(work, 'g10_probe_audit.json'), 'w') as fh:
        json.dump(st, fh, indent=1)
    print('[g10-probe]', json.dumps({k: v for k, v in st.items() if k != 'fired_ids'}), flush=True)
    return st


if __name__ != 'g10_test':
    _g10_probe(work=str(globals().get('ROOT', '/kaggle/working')), arm=G10_ARM, lib_extra=globals().get('LIB_MAX'))
'''


def _fill(text: str, arm: str) -> str:
    probe = ARMS[arm]["probe"]
    out = (text.replace("__ARM__", probe).replace("__NAME__", MSG_NAME).replace("__SHA16__", MSG_SHA256[:16])
           .replace("__SHA__", MSG_SHA256).replace("__FOLDS__", repr(MSG_FOLDS)))
    assert "__" not in out.replace("__name__", "").replace("__init__", ""), "placeholder left"
    compile(out, arm, "exec")
    return out.strip("\n") + "\n"


def probe_cell(arm: str) -> str:
    return _fill(PROBE_CELL, arm)


def pre_cell(arm: str) -> str:
    return _fill(PRE_CELL, arm)


# --- build -----------------------------------------------------------------------------------------------------------

def _sig(nb: dict) -> list:
    return [(mf._src(c), c.get("id"), c["cell_type"]) for c in nb["cells"]]


def reference() -> dict:
    """make_fast's swap-fix-src0-fast, rebuilt, and checked cell for cell against the notebook that was pushed."""
    nb = mf.build(REF_ARM)
    if REF_NB.is_file():
        assert _sig(nb) == _sig(mf._load(REF_NB)), "make_fast no longer reproduces the pushed reference notebook"
    return nb


def build(arm: str) -> dict:
    nb = json.loads(json.dumps(reference()))
    ids = [c.get("id") for c in nb["cells"]]
    assert PROBE_ID not in ids and PRE_ID not in ids
    nb["cells"].insert(ids.index(mf.GATE_ID), mr._code(pre_cell(arm), PRE_ID))
    nb["cells"].append(mr._code(probe_cell(arm), PROBE_ID))
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile(mf._src(c), c.get("id", "?"), "exec")
    nb["metadata"]["g10_probe"] = {"arm": arm, "probe": ARMS[arm]["probe"], "slug": ARMS[arm]["slug"],
                                   "reference": REF_ARM, "dataset": DATASET, "table": MSG_NAME,
                                   "table_sha256": MSG_SHA256, "git": mr._git_commit()}
    return nb


def write(arm: str) -> Path:
    nb = build(arm)
    for t in (probe_cell(arm), pre_cell(arm)):
        for bad in ("\u2014", "/home/", "/root/", "src_mask", "pc_src", "COMMIT_MODE"):
            assert bad not in t, bad
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {m0._rel(path)}: {len(nb['cells'])} cells ({path.stat().st_size / 1e6:.2f} MB)")
    return path


def notebook_of(arm: str) -> dict:
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    return mf._load(path) if path.is_file() else build(arm)


def rerun_report(arm: str, nb: dict | None = None) -> dict:
    """Without our two cells the notebook equals the pushed reference cell for cell (source, id, type), and the
    reference passes make_fast's own rerun proof; the probe is the last cell, the preflight is inert and sits right
    before the W19 gate; the two arms differ in the G10_ARM line only."""
    nb = nb if nb is not None else notebook_of(arm)
    ids = [c.get("id") for c in nb["cells"]]
    assert ids.count(PROBE_ID) == 1 and ids.count(PRE_ID) == 1
    assert ids[-1] == PROBE_ID, "the probe is the last cell"
    assert ids.index(PRE_ID) + 1 == ids.index(mf.GATE_ID), "the preflight goes right before the gate"
    by = {c.get("id"): c for c in nb["cells"]}
    assert mf._src(by[PROBE_ID]) == probe_cell(arm) and mf._src(by[PRE_ID]) == pre_cell(arm)
    mf._gate_is_inert(mf._src(by[PRE_ID]))
    base = {"cells": [c for c in nb["cells"] if c.get("id") not in (PROBE_ID, PRE_ID)], "metadata": nb["metadata"]}
    if REF_NB.is_file():
        assert _sig(base) == _sig(mf._load(REF_NB)), "non-probe cells differ from the pushed reference"
    parent = mf.rerun_report(REF_ARM, base)
    other = [a for a in ARMS if a != arm][0]
    d = m0._code_lines_changed(probe_cell(other), probe_cell(arm))
    assert len(d) == 2 and all("G10_ARM = " in ln for ln in d), d
    tail = nb["cells"][ids.index(PROBE_ID) - 1]
    assert tail.get("id") == "7b19f7a0", "the probe follows the V66AG proof cell"
    return {"cells": len(nb["cells"]), "probe_index": ids.index(PROBE_ID), "preflight_index": ids.index(PRE_ID),
            "reference_proof": parent, "arms_differ_in": d}


# --- local runs of OUR cells ------------------------------------------------------------------------------------

def probe_namespace(arm: str) -> dict:
    """The probe cell's definitions (executed with __name__ 'g10_test', so its last statement does not run)."""
    g = {"__name__": "g10_test"}
    exec(compile(probe_cell(arm), PROBE_ID, "exec"), g)
    return g


def stage_input(dest: Path) -> Path:
    """A fake /kaggle/input with the key table where a mounted dataset puts it."""
    import gzip
    p = dest / "datasets" / "owner" / DATASET / MSG_NAME
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(gzip.decompress(MSG_TABLE.read_bytes()))
    assert hashlib.sha256(p.read_bytes()).hexdigest() == MSG_SHA256
    return dest


def run_preflight_locally(arm: str, inp: Path, rerun: bool = False) -> dict:
    src = pre_cell(arm).replace("'/kaggle/input'", repr(str(inp)))
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(src, PRE_ID, "exec"), {"RUN_PIPELINE": rerun})
    return {"printed": buf.getvalue().strip()}


def smoke(arm: str) -> dict:
    nb = notebook_of(arm)
    rep = {"rerun": rerun_report(arm, nb)}
    res = m0.scan(nb)
    assert not res["uses"], res["uses"]
    rep["src0_scan"] = {"layers": res["layers"], "uses": 0}
    rep["static"] = m0.static_checks(nb)["uses"]
    with tempfile.TemporaryDirectory() as td:
        inp = stage_input(Path(td) / "input")
        rep["preflight_fast"] = run_preflight_locally(arm, inp)
        rep["preflight_rerun"] = run_preflight_locally(arm, inp, rerun=True)
        assert rep["preflight_fast"]["printed"].startswith("[g10] probe preflight ok")
        assert rep["preflight_rerun"]["printed"] == ""
    return rep


# --- the probe cell on the banks' reference lists ------------------------------------------------------------------

def _rr(L: list, tkey, key: dict) -> tuple[float, int]:
    for i, s in enumerate(L[:25]):
        if tkey is not None and key.get(s) == tkey:
            return 1.0 / (i + 1), i + 1
    return 0.0, 0


def bank_read(name: str) -> dict:
    """Run OUR probe cell (both arms) on a bank's reference lists: swap-fix's chain replayed as G9 does it
    (dedup(swap a15(fork))), the kernel's frozen_candidate_evidence, LIB_MAX = the e160 library max. Reports fire
    counts, correct leaders per arm, the exact actual delta vs the formula delta, and the correction terms."""
    import pandas as pd
    import g9_glice_vote as g9
    from casmi.metric import mkey
    B = g9.bank(name)
    fork = {m: B.lists[m] for m in B.lists}
    ref = g9.dedup(B, g9.swap(B, fork, g9.A15))
    mids = list(B.mids)
    sub_ids = sorted(ref)
    key = dict(B.key)
    for d in ("C", "[He]", "[Ne]", "[Ar]"):
        key[d] = mkey(d)
    out = {"bank": name, "n": len(mids), "lists": len(sub_ids)}
    ns = probe_namespace(next(iter(ARMS)))
    keys, _ = ns["_g10_keyer"]()
    ik, mk, _ = ns["_g10_table"](str(stage_input(Path(tempfile.mkdtemp()) / "input")))
    # parity: the cell's membership on the truths = G9's train fold (docs/G9_GLICE_VOTE.md 1.4)
    sub9 = g9.load_subsets()
    sub9 = sub9[sub9.bank == name]
    g9_train = set(sub9[sub9.msg_fold == "train"].molecule_id.astype(str))
    cell_train = {m for m in mids if ns["_g10_in_train"](B.truth[m], keys, ik, mk)}
    out["truth_train_parity"] = {"g9_train": len(g9_train), "cell_train": len(cell_train),
                                 "equal": cell_train == g9_train}
    before = {m: _rr(ref[m], B.tkey.get(m), key) for m in mids}
    res = {}
    for arm, a in ARMS.items():
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "work"
            work.mkdir()
            pd.DataFrame({"molecule_id": sub_ids, "smiles": [";".join(ref[m]) for m in sub_ids]}).to_csv(
                work / "submission.csv", index=False)
            shutil.copyfile(B.d / "frozen_candidate_evidence.parquet", work / "frozen_candidate_evidence.parquet")
            inp = stage_input(Path(td) / "input")
            g = probe_namespace(arm)
            audit = g["_g10_probe"](work=str(work), inp=str(inp), arm=a["probe"], lib_extra=dict(B.lm))
            new = pd.read_csv(work / "submission.csv", dtype=str, keep_default_na=False)
            new_l = {str(m): x.split(";") for m, x in zip(new.molecule_id, new.smiles)}
        fired = set(audit["fired_ids"])
        after = {m: _rr(new_l[m], B.tkey.get(m), key) for m in mids}
        k = sum(1 for m in mids if m in fired and before[m][1] == 1)
        loss_r = {}
        c = 0.0
        for m in mids:
            if m in fired and before[m][1] != 1:
                r = before[m][1]
                lo = before[m][0] - after[m][0]
                exp = 0.0 if r == 0 else (1 / r - 1 / (r + 1) if r < 25 else 1 / 25)
                assert abs(lo - exp) < 1e-12, (m, r, lo, exp)
                c += lo
                b = "absent" if r == 0 else ("2" if r == 2 else ("3-5" if r <= 5 else "6-25"))
                loss_r[b] = loss_r.get(b, 0) + 1
        for m in mids:
            if m in fired and before[m][1] == 1:
                assert after[m] == (0.5, 2), m
            if m not in fired:
                assert after[m] == before[m], m
        actual = sum(after[m][0] - before[m][0] for m in mids) / len(mids)
        formula = -(0.5 * k + c) / len(mids)
        tr_fired = sum(1 for m in fired if m in g9_train)
        res[arm] = {"fired": len(fired), "fired_truth_in_bank": len(fired & set(mids)), "k_correct_leaders": k,
                    "wrong_leader_fired": len(fired & set(mids)) - k, "truth_rank_when_wrong": loss_r,
                    "c_correction": round(c, 4), "c_over_k": round(c / k, 4) if k else None,
                    "c_per_molecule": round(c / len(mids), 5), "actual_delta": round(actual, 5),
                    "formula_delta": round(formula, 5), "exact": abs(actual - formula) < 1e-12,
                    "fired_truth_msg_train": tr_fired,
                    "audit": {kk: v for kk, v in audit.items() if kk not in ("fired_ids", "table")}}
    k1 = res["swap-fix-src0-probe-msgtrain"]["k_correct_leaders"]
    k2 = res["swap-fix-src0-probe-msgother"]["k_correct_leaders"]
    nonlib = res["swap-fix-src0-probe-msgtrain"]["audit"]["nonlib"]
    r1 = sum(1 for m in mids if before[m][1] == 1)
    out.update(arms=res, k1=k1, k2=k2, share=round(k1 / (k1 + k2), 4) if k1 + k2 else None,
               nonlib=nonlib, correct_leaders_all=r1, mrr_ref=round(sum(v[0] for v in before.values()) / len(mids), 4))
    lib_correct = r1 - k1 - k2
    out["correct_leaders_library_lists"] = lib_correct
    return out


def bank(json_out: Path | None = None) -> dict:
    res = {}
    for name in ("np", "v1"):
        res[name] = bank_read(name)
        r = res[name]
        kc.say(f"bank {name}: n {r['n']}, non-library {r['nonlib']}, correct leaders {r['correct_leaders_all']} "
               f"(library lists {r['correct_leaders_library_lists']}), k1 {r['k1']} k2 {r['k2']} share {r['share']}, "
               f"truth parity {r['truth_train_parity']}")
        for arm, x in r["arms"].items():
            kc.say(f"  {arm}: fired {x['fired']}, k {x['k_correct_leaders']}, wrong {x['wrong_leader_fired']} "
                   f"{x['truth_rank_when_wrong']}, c {x['c_correction']} (c/k {x['c_over_k']}), actual "
                   f"{x['actual_delta']} = formula {x['formula_delta']} ({x['exact']}), {x['audit']['seconds']} s")
    if json_out:
        json_out.parent.mkdir(parents=True, exist_ok=True)
        json_out.write_text(json.dumps(res, indent=1, default=str) + "\n")
    return res


# --- Kaggle ----------------------------------------------------------------------------------------------------------

def dataset() -> int:
    import kaggle_publish as kp
    assert hashlib.sha256(MSG_TABLE.read_bytes()).hexdigest() == MSG_GZ_SHA256
    return kp.main(["--name", DATASET, "--src", str(MSG_TABLE.relative_to(ROOT)), "--title", DATASET,
                    "--message", f"G10 probe key table: G9's {MSG_TABLE.name} (MassSpecGym InChIKey14, fold, metric "
                                 f"key), sha256 {MSG_GZ_SHA256[:16]}; Kaggle stores it decompressed as {MSG_NAME}"])


def _body(arm: str, own: str, cpu: bool) -> dict:
    """make_fast's push body for the reference (fork data sources, kernel sources, Docker image; private, internet
    off) plus our private key-table dataset. The CPU copy is the same notebook under a g10-probe-cpu-* slug."""
    a = ARMS[arm]
    nb = mf._load(write(arm))
    res = m0.scan(nb)
    if res["uses"]:
        kc.die(f"src0 scan found {len(res['uses'])} uses; not pushing")
    rerun_report(arm, nb)
    _, meta = mr.fork_notebook()
    slug, title = (a["cpu_slug"], a["cpu_title"]) if cpu else (a["slug"], a["title"])
    assert title.lower().replace(" ", "-") == slug and len(slug) <= 50
    assert not cpu or not slug.startswith("casmi"), "CPU kernels stay outside the casmi* prefix"
    ds = list(meta["datasetDataSources"]) + [f"{own}/{DATASET}"]
    body = {"slug": f"{own}/{slug}", "newTitle": title, "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": not cpu, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": ds,
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [], "categoryIds": []}
    if not cpu:
        body["machineShape"] = meta.get("machineShape") or "NvidiaTeslaT4"
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body


def _log_push(arm: str, slug: str, ver, cpu: bool, extra: dict | None = None) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": arm, "slug": slug, "version": ver, "cpu": cpu, **(extra or {}),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def cpu_push(arm: str, own: str) -> int:
    body = _body(arm, own, cpu=True)
    d = mf._save(body)
    slug = ARMS[arm]["cpu_slug"]
    kc.say(f"pushed {d.get('ref')} version {d.get('versionNumber')} (CPU, no accelerator, no GPU lease)")
    _log_push(arm, slug, d.get("versionNumber"), True)
    mf._metadata(own, slug)
    return 0


def push(arm: str, own: str, a: argparse.Namespace) -> int:
    """GPU fast commit of OUR probe kernel. The brief's rule: at least ``--min-gpu-h`` (0.3) GPU h left; a fast commit
    runs about 1 GPU min. No account-wide kernel listing (we only read our own kernels); the lease file is written."""
    slug = ARMS[arm]["slug"]
    body = _body(arm, own, cpu=False)
    left = mf.gpu_left()
    kc.say(f"  GPU quota left {left:.2f} h (need >= {a.min_gpu_h:.2f} h)")
    if left < a.min_gpu_h:
        kc.die(f"GPU quota left {left:.2f} h < {a.min_gpu_h:.2f} h: not pushing {slug}")
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} 3\n")
    d = mf._save(body)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} (GPU T4, fast commit; lease logs/gpu_lease/{slug})")
    _log_push(arm, slug, ver, False, {"gpu_left_h_before": left})
    mf._metadata(own, slug)
    if not a.wait:
        return 0
    return wait(arm, own, ver, a, cpu=False)


def requeue(arm: str, own: str, a: argparse.Namespace) -> int:
    """Delete OUR GPU probe kernel and push it fresh (the 12-08 15:20 fix for a stuck QUEUED entry)."""
    slug = ARMS[arm]["slug"]
    assert slug in OWN
    st, _ = kc.kernel_status(own, slug)
    if (st or "QUEUED") != "QUEUED":
        kc.die(f"{slug} is {st}, not QUEUED: not deleting")
    kc.say(f"  DeleteKernel {own}/{slug}: {kc.rpc('kernels.KernelsApiService', 'DeleteKernel', {'userName': own, 'kernelSlug': slug})}")
    _log_push(arm, slug, None, False, {"deleted": True})
    return push(arm, own, a)


def _unlease(slug: str) -> None:
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass


def wait(arm: str, own: str, ver, a: argparse.Namespace, cpu: bool) -> int:
    """Poll our own kernel (every --poll-s, 300 s by default: AGENT_RULES). A GPU kernel QUEUED for more than
    ``--requeue-s`` is deleted and pushed fresh once (our slug only)."""
    slug = ARMS[arm]["cpu_slug" if cpu else "slug"]
    assert slug in OWN
    t0, t_q, last, n_req = time.time(), time.time(), None, 0
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)[:200]
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  kernel {slug} v{ver}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last, t_q = st, time.time()
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            if not cpu:
                _unlease(slug)
            break
        if (not cpu and st == "QUEUED" and time.time() - t_q > a.requeue_s and n_req < a.max_requeue):
            n_req += 1
            kc.say(f"  {slug} QUEUED for {time.time() - t_q:.0f} s: delete + fresh push ({n_req})")
            kc.say(f"  DeleteKernel: {kc.rpc('kernels.KernelsApiService', 'DeleteKernel', {'userName': own, 'kernelSlug': slug})}")
            _log_push(arm, slug, ver, False, {"deleted": True})
            d = mf._save(_body(arm, own, cpu=False))
            ver = d.get("versionNumber")
            _log_push(arm, slug, ver, False, {"requeue": n_req})
            kc.say(f"  re-pushed {d.get('ref')} version {ver}")
            t_q, last = time.time(), None
        if time.time() - t0 > a.timeout:
            kc.die(f"{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(60.0, a.poll_s))
    if a.fetch and st in ("COMPLETE", "ERROR"):
        if ver in (None, "current"):
            ver = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]["currentVersionNumber"]
        fetch(own, slug, f"v{ver}")
    return 0 if st == "COMPLETE" else 1


def fetch(own: str, slug: str, tag: str) -> Path:
    """submission.csv and the run log into dist/kaggle/output/<slug>_<tag>/ (make_fast.fetch for our own slugs)."""
    import requests
    assert slug in OWN
    dest = FETCH_DIR / f"{slug}_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", {"userName": own, "kernelSlug": slug,
                                                                       "pageSize": 200})
    names = [f.get("fileName") or "" for f in d.get("files", []) or []]
    n = 0
    for f in d.get("files", []) or []:
        if mf.KEEP.match(f.get("fileName") or ""):
            r = requests.get(f["url"], timeout=600)
            if r.status_code < 400:
                (dest / f["fileName"]).write_bytes(r.content)
                n += 1
    raw = d.get("log") or ""
    try:
        items = json.loads(raw)
    except ValueError:
        items = []
    lines = []
    for it in items if isinstance(items, list) else []:
        for ln in str(it.get("data", "")).splitlines():
            lines.append(f"{float(it.get('time') or 0.0):8.1f} {ln}")
    if not lines:
        lines = kc.log_text_lines(raw)
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    (dest / "output_files.json").write_text(json.dumps(sorted(names), indent=1) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {m0._rel(dest)}; {len(names)} output files")
    for ln in lines:
        if "[g10]" in ln or "[w19]" in ln or "Traceback" in ln or "Error" in ln[:200]:
            kc.say("  " + ln[:400])
    return dest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("notebook", "smoke", "bank", "dataset", "cpu-push", "cpu-wait", "cpu-fetch", "push",
                                   "wait", "fetch", "requeue"))
    p.add_argument("--arm", default="all", choices=tuple(ARMS) + ("all",))
    p.add_argument("--owner", default=None)
    p.add_argument("--json", type=Path, default=None)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--min-gpu-h", type=float, default=0.3)
    p.add_argument("--poll-s", type=float, default=300.0)
    p.add_argument("--requeue-s", type=float, default=300.0)
    p.add_argument("--max-requeue", type=int, default=2)
    p.add_argument("--timeout", type=float, default=3600.0)
    p.add_argument("--version-tag", default="current")
    a = p.parse_args(argv)
    arms = list(ARMS) if a.arm == "all" else [a.arm]
    if a.cmd == "notebook":
        for arm in arms:
            write(arm)
        return 0
    if a.cmd == "smoke":
        for arm in arms:
            kc.say(f"smoke OK {arm}: " + json.dumps(smoke(arm), default=str)[:3000])
        return 0
    if a.cmd == "bank":
        bank(a.json or LOG_DIR / "bank.json")
        return 0
    if a.cmd == "dataset":
        return dataset()
    own = kc.owner(a.owner)
    if a.cmd == "cpu-push":
        for arm in arms:
            cpu_push(arm, own)
        return 0
    if len(arms) != 1:
        p.error(f"{a.cmd} needs one --arm")
    arm = arms[0]
    if a.cmd == "push":
        return push(arm, own, a)
    if a.cmd == "requeue":
        return requeue(arm, own, a)
    if a.cmd in ("cpu-wait", "wait"):
        return wait(arm, own, a.version_tag.lstrip("v") if a.version_tag != "current" else "current", a,
                    cpu=a.cmd == "cpu-wait")
    fetch(own, ARMS[arm]["cpu_slug" if a.cmd == "cpu-fetch" else "slug"], a.version_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
