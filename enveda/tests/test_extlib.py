"""Tests for casmi.extlib (ROADMAP R2): parsers, adduct mapping, filters, dedup, library build."""

from __future__ import annotations

import io
import json
import zipfile

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

from casmi import extlib
from casmi.adducts import TEST_ADDUCTS
from casmi.chem import mono_mass, std_mol
from casmi.config import Config

KNOWN = {"[M+H]+": 100, "[M-H]-": 50, "[M+Na]+": 20, "[M+CH2O2-H]-": 10, "[M+2H]2+": 3,
         "[M-H2O+H]+": 5, "[2M+H]+": 4, "[M]+": 2}


def test_iter_json_array_small_chunks():
    data = [{"a": "x]y,[z", "b": [1, 2, {"c": "}"}]}, {"peaks_json": "[[1.0,2.0],[3.0,4.0]]"}, {}]
    text = json.dumps(data, indent=4)
    for chunk in (3, 7, 64, 1 << 20):
        got = list(extlib.iter_json_array(io.StringIO(text), chunk_chars=chunk))
        assert got == data
    assert list(extlib.iter_json_array(io.StringIO("[]"))) == []


def test_adduct_mapper():
    m = extlib.AdductMapper(KNOWN)
    assert [n for n, _ in m.candidates("M+H", "positive")] == ["[M+H]+"]
    assert [n for n, _ in m.candidates("[M+HCOO]-", None)] == ["[M+CH2O2-H]-"]
    assert [n for n, _ in m.candidates("M+FA-H", "negative")] == ["[M+CH2O2-H]-"]
    assert [n for n, _ in m.candidates("[M+H-H2O]+", None)] == ["[M-H2O+H]+"]
    # charge-less "M+2H" may be charge 1 (unknown here) or 2
    assert "[M+2H]2+" in [n for n, _ in m.candidates("M+2H", "positive")]
    assert m.candidates("M+K", "positive") == []
    assert m.candidates("not an adduct", "positive") is None


def test_parse_collision_energy():
    pce = extlib.parse_collision_energy
    assert pce("20(NCE)", 500.0) == ([20.0], "NCE")
    assert pce("40 eV", 300.0) == ([40.0], "eV")
    assert pce("10V", 300.0) == ([10.0], "V")
    assert pce("Ramp 20-40 eV", 300.0) == ([20.0, 40.0], "eV")
    assert pce("20,40,60", 300.0, units_hint="eV") == ([20.0, 40.0, 60.0], "eV")
    assert pce("30", 250.0, units_hint="NCE") == ([15.0], "NCE")
    assert pce("30%", 250.0, charge=2) == ([13.5], "NCE")
    assert pce(None, 300.0) == (None, "unknown")
    assert pce("HCD", 300.0) == (None, "unknown")


def test_resolve_structure():
    st, smi, ik, f, m = extlib.resolve_structure(("smiles", "OC(=O)c1ccccc1O"))
    assert st == "ok" and ik.startswith("YGSDEFSMJLZEOE") and f == "C7H6O3"
    assert abs(m - 138.0317) < 1e-3
    assert extlib.resolve_structure(("smiles", "CC(=O)[O-].[Na+]"))[0] == "multi_component"
    assert extlib.resolve_structure(("smiles", "C[N+](C)(C)C"))[0] == "charged"
    assert extlib.resolve_structure(("smiles", "[13CH3]O"))[0] == "isotope_label"
    assert extlib.resolve_structure(("smiles", "C1CC"))[0] == "bad_structure"
    assert extlib.resolve_structure(("smiles", "CC(=O)[O-]"))[0] == "ok"   # neutralised
    st, smi, *_ = extlib.resolve_structure(("inchi", "InChI=1S/C2H6O/c1-2-3/h3H,2H2,1H3"))
    assert st == "ok" and smi == "CCO"


def _rec(sid, smiles, adduct, mode, prec=None, n_peaks=6, drop=None, shift=0.0, **kw):
    m = mono_mass(std_mol(smiles))
    a = TEST_ADDUCTS[adduct]
    p = a.precursor_mz(m) + shift if prec is None else prec
    mz = np.linspace(50.0, p - 5.0, n_peaks)
    it = np.linspace(10.0, 1000.0, n_peaks)
    return extlib.RawRecord(source_id=sid, sub_lib="lib", smiles=smiles, adduct=adduct, ionization_mode=mode,
                            precursor_mz=p, instrument_type="LC-ESI-QTOF", ms_level=2,
                            collision_energy="20 eV", mzs=mz, intensities=it, licence="CC0", drop=drop, **kw)


def test_stager_filters_and_schema(tmp_path):
    cfg = Config()
    m = extlib.AdductMapper(KNOWN)
    recs = [
        _rec("a", "OC(=O)c1ccccc1O", "[M+H]+", "positive"),
        _rec("b", "OC(=O)c1ccccc1O", "[M-H]-", "negative"),
        _rec("c", "OC(=O)c1ccccc1O", "[M+H]+", "positive", shift=0.05),          # ppm
        _rec("d", "OC(=O)c1ccccc1O", "[M+H]+", "positive", n_peaks=2),           # peaks
        _rec("e", "OC(=O)c1ccccc1O", "[M+H]+", "positive", drop="nist"),
        _rec("f", "CC(=O)[O-].[Na+]", "[M+H]+", "positive", prec=83.0),
        _rec("g", "OC(=O)c1ccccc1O", "[M+H]+", "negative"),                       # polarity
        _rec("a", "OC(=O)c1ccccc1O", "[M+H]+", "positive"),                       # duplicate
        _rec("h", "OC(=O)c1ccccc1O", "[M+K]+", "positive", prec=177.0),
    ]
    recs.append(extlib.RawRecord(source_id="i", smiles=None, adduct="[M+H]+", ionization_mode="positive",
                                 precursor_mz=100.0, mzs=np.array([1.0, 2.0, 3.0]),
                                 intensities=np.array([1.0, 2.0, 3.0])))
    with extlib.Stager("unit", cfg, m, tmp_path / "st", n_jobs=1) as st:
        st.add_all(recs)
    info = st.info()
    d = info["drops"]
    assert info["n_staged"] == 2
    assert d["ppm_gt_max"] == 1 and d["lt_min_peaks"] == 1 and d["nist"] == 1
    assert d["multi_component"] == 1 and d["polarity_mismatch"] == 1
    assert d["duplicate_in_source"] == 1 and d["adduct_unknown"] == 1 and d["no_structure"] == 1
    t = pq.read_table(tmp_path / "st" / "part-000.parquet")
    assert t.schema.equals(extlib.STAGE_SCHEMA)
    df = t.to_pandas()
    assert list(df["adduct"]) == ["[M+H]+", "[M-H]-"]
    assert (df["ingest_lib"] == "ext_unit").all()
    assert (df["precursor_error_ppm"] < 1.0).all()
    assert (df["inchikey14"] == "YGSDEFSMJLZEOE").all()
    assert df["spectrum_id"].tolist() == ["ext_unit:a", "ext_unit:b"]
    assert df["collision_energy_orig_units"].tolist() == ["eV", "eV"]
    assert df["base_peak_intensity"].isna().all()           # max 1000 = normalised scale
    assert df["instrument_family"].tolist() == ["qtof", "qtof"]
    assert all(abs(max(x) - 1.0) < 1e-6 for x in df["ms2_normalized_intensities"])


def test_nist_flag():
    assert extlib.nist_flag("NIST14", library="GNPS-LIBRARY")
    assert not extlib.nist_flag("Commercial", library="GNPS-LIBRARY")
    assert not extlib.nist_flag("NIST14", library="GNPS-NIST14-MATCHES")
    assert extlib.nist_flag(None, library="NIST Glycan Reference Library")


def test_massbank_msp_parser(tmp_path):
    text = """Name: Salicylic acid
DB#: MSBNK-TEST-XX000001
InChIKey: YGSDEFSMJLZEOE-UHFFFAOYSA-N
SMILES: OC(=O)c1ccccc1O
Precursor_type: [M-H]-
Spectrum_type: MS2
PrecursorMZ: 137.0244
Instrument_type: LC-ESI-QTOF
Instrument: maXis
Ion_mode: NEGATIVE
Collision_energy: 20(NCE)
Comments: Parent=137.0244
Num Peaks: 3
65.0 10
93.0344 999
137.0244 50

Name: EI record
DB#: MSBNK-TEST-XX000002
SMILES: CCO
Spectrum_type: MS1
Num Peaks: 1
31.0 999
"""
    p = tmp_path / "mb.msp"
    p.write_text(text)
    recs = list(extlib.iter_massbank_msp(p, {"MSBNK-TEST-XX000001": "CC BY"}))
    assert len(recs) == 2
    r = recs[0]
    assert r.source_id == "MSBNK-TEST-XX000001" and r.sub_lib == "TEST" and r.licence == "CC BY"
    assert r.adduct == "[M-H]-" and r.ms_level == 2 and r.instrument_type == "LC-ESI-QTOF; maXis"
    assert np.allclose(r.mzs, [65.0, 93.0344, 137.0244]) and r.intensities[1] == 999
    assert recs[1].ms_level == 1


def test_mona_and_gnps_parsers(tmp_path):
    rec = {"id": "X1", "compound": [{"kind": "biological", "inchi": "InChI=1S/C2H6O/c1-2-3/h3H,2H2,1H3",
                                     "metaData": [{"name": "SMILES", "value": "CCO", "computed": False}]}],
           "metaData": [{"name": "ms level", "value": "MS2"}, {"name": "precursor type", "value": "[M+H]+"},
                        {"name": "precursor m/z", "value": "47.0491"}, {"name": "ionization mode", "value": "positive"},
                        {"name": "instrument type", "value": "LC-ESI-QTOF"}, {"name": "collision energy", "value": "10 eV"}],
           "spectrum": "29.0:10 31.0:100 47.0:5", "tags": [{"text": "Lib1", "ruleBased": False}],
           "library": {"library": "Lib1"}}
    skip = dict(rec, id="X2", tags=[{"text": "Enveda-180", "ruleBased": False}])
    insil = dict(rec, id="X3", tags=[{"text": "In-Silico", "ruleBased": False}])
    nist = dict(rec, id="X4", library={"library": "NIST Glycan Reference Library"})
    zp = tmp_path / "m.zip"
    with zipfile.ZipFile(zp, "w") as z:
        z.writestr("m.json", "[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in (rec, skip, insil, nist)) + "\n]")
    out = list(extlib.iter_mona_json(zp))
    assert [r.drop for r in out] == [None, "skipped_subset", "in_silico", "nist"]
    assert out[0].smiles == "CCO" and out[0].ms_level == 2 and out[0].sub_lib == "Lib1"
    assert np.allclose(out[0].mzs, [29.0, 31.0, 47.0])
    g = [{"spectrum_id": "CCMSLIB1", "library_membership": "GNPS-LIBRARY", "Smiles": "CCO", "INCHI": "N/A",
          "Adduct": "M+H", "Ion_Mode": "Positive", "Precursor_MZ": "47.0491", "Instrument": "qTof",
          "ms_level": "2", "Compound_Source": "Commercial", "peaks_json": "[[29.0,10.0],[31.0,100.0]]"},
         {"spectrum_id": "CCMSLIB2", "library_membership": "GNPS-LIBRARY", "Compound_Source": "NIST14",
          "peaks_json": "[]"}]
    gp = tmp_path / "g.json"
    gp.write_text(json.dumps(g, indent=2))
    out = list(extlib.iter_gnps_json(gp))
    assert out[0].adduct == "M+H" and out[0].inchi is None and out[0].licence.startswith("CC0")
    assert np.allclose(out[0].intensities, [10.0, 100.0])
    assert out[1].drop == "nist"


def test_dedup_rules():
    cfg = Config()
    base_mz = np.array([50.0, 80.0, 120.0], np.float32)
    other_mz = np.array([55.0, 85.0, 125.0], np.float32)
    it = np.array([0.2, 1.0, 0.5], np.float32)
    peaks_by_row = {0: base_mz, 1: base_mz, 2: other_mz, 3: base_mz, 4: base_mz, 5: other_mz}
    meta = pd.DataFrame({
        "row": [0, 1, 2, 3, 4, 5],
        "source": ["s1", "s1", "s1", "s2", "s1", "s2"],
        "inchikey14": ["T", "T", "T", "N", "N", "N"],
        "adduct": ["[M+H]+"] * 6,
        "instrument_family": ["qtof", "orbitrap", "orbitrap", "qtof", "qtof", "qtof"],
        "priority": [0, 0, 0, 1, 0, 1],
    })

    def peaks(rows, sources):
        return extlib._flat([peaks_by_row[int(r)] for r in rows], [it for _ in rows])

    tpk = {"T|[M+H]+": extlib._flat([base_mz], [it])}
    dec = extlib.dedup(meta, peaks, {"T|[M+H]+|qtof"}, {"T|[M+H]+"}, {"T"}, lambda prs: tpk, cfg)
    # row 0: covered; row 1: same peaks as train -> dup_train; row 2: new peaks -> keep;
    # rows 3 and 4 (structure N, same peaks): the earlier source keeps it; row 5 differs -> keep
    assert dec.tolist() == ["train_covered", "dup_train", "keep", "dup_ext", "keep", "keep"]


def test_final_file_builds_library(tmp_path):
    from casmi.library import Library

    cfg = Config()
    m = extlib.AdductMapper(KNOWN)
    recs = [_rec(f"r{i}", s, a, "positive" if a.endswith("+") else "negative", n_peaks=8 + i)
            for i, (s, a) in enumerate([("OC(=O)c1ccccc1O", "[M+H]+"), ("CCCCCCCCCC(=O)O", "[M-H]-"),
                                        ("c1ccc2[nH]ccc2c1", "[M+H]+"), ("OC(=O)c1ccccc1O", "[M-H]-")])]
    with extlib.Stager("unit", cfg, m, tmp_path / "st", n_jobs=1) as st:
        st.add_all(recs)
    t = pq.read_table(tmp_path / "st" / "part-000.parquet")
    import pyarrow as pa

    t = t.append_column("in_train", pa.array([False] * t.num_rows)).append_column(
        "mkey", pa.array([None] * t.num_rows, pa.string()))
    t = t.select(list(extlib.FINAL_COLUMNS))
    d = tmp_path / "final"
    d.mkdir()
    pq.write_table(t, d / "extlib_unit.parquet")
    for pre in (True, False):
        lib = Library.build(d, cfg, out_dir=tmp_path / f"lib_{pre}", precleaned=pre)
        assert lib.n_spectra == 4 and lib.n_structures == 3
        assert set(lib.meta["ingest_lib"]) == {"ext_unit"}
        assert lib.meta["spectrum_id"].str.startswith("ext_unit:").all()


def test_zip_stream_and_aliases():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("a.json", "[\n" + ",\n".join(json.dumps({"id": i}) for i in range(5000)) + "\n]")
    lines = list(extlib.open_zip_stream(io.BytesIO(buf.getvalue())))
    assert len(lines) == 5002 and json.loads(lines[-2]) == {"id": 4999}
    m = extlib.AdductMapper(KNOWN)
    assert [n for n, _ in m.candidates("[M+FA]-", None)] == ["[M+CH2O2-H]-"]   # MSnLib spelling
    # acylcarnitine deposited as the cation with a free acid: read as the zwitterion
    st, smi, ik, f, mass = extlib.resolve_structure(("smiles", "CCCC(=O)OC(CC(=O)O)C[N+](C)(C)C"))
    assert st == "ok" and "[O-]" in smi and "[N+]" in smi and f == "C11H21NO4"


# --- stage lib_ext (casmi.libmatch, R2 part) ---------------------------------------------

from types import SimpleNamespace  # noqa: E402

from casmi import libmatch, paths, pipeline  # noqa: E402
from casmi.config import load_config  # noqa: E402


def _ext_cfg(ext_dir, **kw) -> Config:
    base = load_config(paths.CONFIGS / "b1_library.yaml").replace(
        db_tiers=("np",), n_jobs=1, mkey_cache=False, batch_molecules=50,
        extlib_lib_dir=str(ext_dir), extlib_thresholds=(("gnps", 0.5, 2),),
        pipeline_stages=("mass", "pool", "lib", "lib_ext", "features", "score", "assemble"))
    return base.replace(**kw) if kw else base


def _ext_copy(synthetic_train, tmp_path):
    """External library = the synthetic train spectra relabelled as source "gnps"."""
    import pyarrow as pa

    from casmi.library import Library

    src = sorted((synthetic_train["out"] / "spectra").glob("*.parquet"))
    d = tmp_path / "ext_in"
    d.mkdir()
    for i, f in enumerate(src):
        t = pq.read_table(f)
        t = t.set_column(t.schema.get_field_index("ingest_lib"), "ingest_lib",
                         pa.array(["ext_gnps"] * t.num_rows, pa.string()))
        pq.write_table(t, d / f"part{i}.parquet")
    out = tmp_path / "ext_lib"
    lib = Library.build(d, Config(), out_dir=out, precleaned=True)
    st = pd.read_parquet(synthetic_train["out"] / "structures.parquet", columns=["ik14", "mkey"])
    st = st[st["ik14"].isin(set(lib.struct_ik14))].assign(in_train=True)
    st.to_parquet(out / "ext_structures.parquet", index=False)
    libmatch.clear_library_cache()
    return out


def test_ext_combined_rules():
    cfg = Config(fusion_lib_cos_min=0.95, fusion_lib_min_matched=4)
    df = pd.DataFrame({"ext_pass": [True, False, False, True, False],
                       "ext_pass_cos": [0.6, np.nan, np.nan, 0.99, np.nan],
                       "ext_pass_n": [3, 0, 0, 9, 0],
                       "ext_best_cos": [0.6, 0.99, 0.1, 0.99, np.nan],
                       "ext_best_n": [3, 9, 2, 9, 0]})
    tc = np.array([np.nan, np.nan, 0.7, 0.97, 0.4])
    tn = np.array([np.nan, np.nan, 5, 6, 3])
    c, n, dec = libmatch.ext_combined(tc, tn, df, cfg)
    assert c[0] >= 0.95 and n[0] == 4 and dec[0]                 # gate passed: promoted to rule 1
    assert c[1] < 0.95 and dec[1]                                # missed the gate: capped below rule 1
    assert c[2] == 0.7 and not dec[2]                            # train evidence is better
    assert c[3] == 0.99 and dec[3]                               # both rule 1: higher cosine wins
    assert c[4] == 0.4 and not dec[4]                            # no external evidence
    c2, _, dec2 = libmatch.ext_combined(tc, tn, df, cfg.replace(extlib_fail_mode="none",
                                                                extlib_promote=False))
    assert c2[0] == 0.6 and np.isnan(c2[1]) and not dec2[1]
    c3, n3, dec3 = libmatch.ext_combined(tc, tn, df, cfg.replace(extlib_fail_mode="train"))
    assert c3[1] == 0.99 and n3[1] == 9 and dec3[1]               # uncapped: rule 1 like a train pair
    with pytest.raises(ValueError):
        libmatch.ext_combined(tc, tn, df, cfg.replace(extlib_fail_mode="bad"))


def test_ext_thresholds_parse():
    g = libmatch.ext_thresholds(Config(extlib_thresholds=(("gnps", 0.7, 3), ("ext_mona", 0.8, 4))))
    assert g == {1: (0.7, 3.0), 2: (0.8, 4.0)}
    with pytest.raises(ValueError):
        libmatch.ext_thresholds(Config(extlib_thresholds=(("nist", 0.7, 3),)))


def test_merge_ext_rows():
    pool = pd.DataFrame({"molecule_id": ["m1", "m1"], "query_mass": [300.0, 300.0],
                         "ik14": ["AAA", "BBB"], "smiles": ["a", "b"], "formula": ["C", "C"],
                         "mono_mass": [300.0, 300.0], "ppm_err": [0.1, 0.2],
                         "tier": ["lib", "np"], "in_np": [True, True]})
    lib = libmatch.lib_candidates_empty().iloc[:0]
    pool = libmatch.merge_pool(pool.iloc[1:], pd.concat([lib, pool.iloc[:1].assign(
        is_lib=True, lib_best_cos=0.8, lib_n_matched=5, lib_n_refs=2)], ignore_index=True))
    ext = libmatch.ext_candidates_empty()
    rows = pd.DataFrame({"molecule_id": ["m1", "m1"], "query_mass": [300.0, 300.0],
                         "ik14": ["BBB", "CCC"], "smiles": ["b", "c"], "formula": ["C", "C"],
                         "mono_mass": [300.0, 300.0], "ppm_err": [0.2, 0.5], "tier": "lib",
                         "is_lib": True, "ext_best_cos": [0.9, 0.3], "ext_best_n": [6, 2],
                         "ext_pass": [True, False], "ext_pass_cos": [0.9, np.nan],
                         "ext_pass_n": [6, 0], "ext_has_tims": False, "ext_best_tims": False,
                         "ext_struct_in_train": False})
    for c in ext.columns:
        if c not in rows.columns:
            rows[c] = np.nan
    out = libmatch.merge_ext(pool, rows[list(ext.columns)], Config(fusion_lib_cos_min=0.95,
                                                                   fusion_lib_min_matched=4))
    o = out.set_index("ik14")
    assert len(out) == 3 and not out.duplicated(["molecule_id", "ik14"]).any()
    assert o.loc["AAA", "lib_best_cos"] == 0.8 and not o.loc["AAA", "ext_decides"]
    assert np.isnan(o.loc["AAA", "ext_best_cos"])
    assert o.loc["BBB", "is_lib"] and o.loc["BBB", "tier"] == "lib" and o.loc["BBB", "db_tier"] == "np"
    assert o.loc["BBB", "lib_best_cos"] >= 0.95 and o.loc["BBB", "ext_decides"]
    assert np.isnan(o.loc["BBB", "lib_train_best_cos"])
    assert o.loc["CCC", "is_lib"] and pd.isna(o.loc["CCC", "db_tier"]) and o.loc["CCC", "lib_best_cos"] == 0.3
    assert o.loc["BBB", "lib_rank"] == 1 and o.loc["BBB", "lib_pool_n"] == 3


def test_lib_ext_stage_and_masks(synthetic_train, tmp_path):
    from casmi.validation import (condition_exclusions, evaluate, load_queries, pipeline_predictor,
                                  summarize)

    ext_dir = _ext_copy(synthetic_train, tmp_path)
    cfg = _ext_cfg(ext_dir)
    assert pipeline.get_stage("lib_ext") is libmatch.stage_lib_ext
    assert pipeline.get_stage("lib") is libmatch.stage_lib
    q, t = load_queries("NP-TIMS", synthetic_train["val_dir"])
    ids = sorted(q["molecule_id"].unique())[:6]
    sub = q[q["molecule_id"].isin(ids)].reset_index(drop=True)
    lib = synthetic_train["library"]
    st = pipeline.State(test_df=sub, db=synthetic_train["db"], extras={"library": lib})
    st = pipeline.run_stages(st, cfg, pipeline.resolve_stages(cfg)[:3])
    before = st.pool.copy()
    st = pipeline.run_stages(st, cfg, pipeline.resolve_stages(cfg)[3:4])
    pool = st.pool
    assert set(libmatch.EXT_MERGE_COLUMNS) <= set(pool.columns)
    assert not pool.duplicated(["molecule_id", "ik14"]).any()
    assert len(pool) >= len(before)
    truth = dict(zip(t["molecule_id"], t["ik14"]))
    for mid in ids:                     # no exclusions: the external copy matches the truth
        r = pool[(pool["molecule_id"] == mid) & (pool["ik14"] == truth[mid])]
        assert len(r) == 1 and r["ext_best_cos"].iloc[0] > 0.99 and bool(r["ext_pass"].iloc[0])
        assert r["ext_best_source"].iloc[0] == "gnps" and r["lib_best_cos"].iloc[0] > 0.99
    # cross-family pairs never set the fusion evidence: where only they exist, ext_best_cos is NaN
    xf = pool[pool["ext_n_refs"].fillna(0) > 0]
    assert "ext_xfam_cos" in xf.columns
    assert (xf["ext_best_cos"].notna() | xf["ext_xfam_cos"].notna() | (xf["ext_best_src"] < 0)).all()
    k = before.set_index(["molecule_id", "ik14"])["lib_best_cos"]
    m = pool.set_index(["molecule_id", "ik14"])
    common = k.index.intersection(m.index)
    assert np.allclose(m.loc[common, "lib_train_best_cos"].to_numpy(float), k.loc[common].to_numpy(float),
                       equal_nan=True)
    # validation masks: under C2 an external structure with the truth mkey (another ik14) goes too
    elib = libmatch.get_ext_library(None, cfg)
    mid = ids[0]
    tr = t.set_index("molecule_id").loc[mid]
    exc = condition_exclusions(t[t["molecule_id"] == mid], "C2", {})
    other = next(i for i, k_ in enumerate(elib.struct_ik14) if str(k_) not in exc[mid].group)
    elib.ext_mkey_index.setdefault(str(tr["mkey"]), []).append(other)
    hooks = SimpleNamespace(excl=exc, condition="C2", library_mask=lambda lib_, m_: None)
    mask = libmatch._ext_mask(elib, mid, hooks)
    a, b = (int(v) for v in elib.struct_spec[other])
    assert mask is not None and mask[a:b].all()
    s_truth = elib.ext_ik14_index[str(tr["ik14"])]
    a, b = (int(v) for v in elib.struct_spec[s_truth])
    assert mask[a:b].all() and mask.sum() < elib.n_spectra
    hooks1 = SimpleNamespace(excl=condition_exclusions(t[t["molecule_id"] == mid], "C1", {}),
                             condition="C1", library_mask=lambda lib_, m_: None)
    assert libmatch._ext_mask(elib, mid, hooks1) is None
    libmatch.clear_library_cache()
    # end to end under C2: the external copy of the truth is hidden (strict checks pass)
    cfg_b1 = cfg.replace(pipeline_stages=("mass", "pool", "lib", "features", "score", "assemble"))
    res = {}
    for name, c in (("b1", cfg_b1), ("ext", cfg)):
        tab, _ = evaluate(pipeline_predictor, c, sets=["NP-TIMS"], conditions=["C2"],
                          val_dir=synthetic_train["val_dir"], library=lib,
                          train_dir=synthetic_train["out"], db=synthetic_train["db"])
        res[name] = summarize(tab, c)["cells"]["NP-TIMS|C2"]["mrr"]
    assert res["ext"] <= res["b1"] + 0.05
    libmatch.clear_library_cache()
