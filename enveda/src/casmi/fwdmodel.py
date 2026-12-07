"""Forward MS/MS model ("fwd", FABLE_INTEL_1207 experiment X3): structure -> spectrum.

Given a candidate structure, the adduct, the collision energy and the instrument of a query
spectrum, the network predicts that spectrum; the candidate's score is the similarity of the
prediction to the query. Trained by us on the cleaned train spectra (encoder bundle, holdout
molecules excluded), so weights and training code ship together (host rule, H9).

Representation
--------------
- Structure (``struct_features``): Morgan count fingerprint (radius ``fwd_fp_radius``,
  ``fwd_fp_bits`` bits, chirality off) of ``chem.fp_mol`` (std_mol + InChI round trip, the
  project convention), values log1p(count), stored sparse (CSR); plus ``DESC_FIELDS`` (16
  scaled descriptors: element counts including H, heavy atoms, rings, aromatic atoms,
  mono mass, formal charge).
- Spectrum condition (``meta_matrix``): adduct one-hot (ten test adducts + other), positive
  polarity, CE / 100, CE missing, merged energies, instrument family one-hot (timstof, qtof,
  orbitrap, other), precursor m/z / 1000 (``META_FIELDS``, 20 values).
- Spectrum (``bin_spectra``): nominal-mass bins n = rint(mz / ``fwd_bin_scale``) (the scale
  1.0005 removes the typical organic mass defect, so a bin is one nominal mass), n <
  ``fwd_n_bins``. Per bin: sqrt of the summed relative intensity (vector L2-normalised) and
  the intensity-weighted mass defect r = mz / scale - n (Da, about -0.2..0.4). The defect
  keeps the exact-mass information a 1 Da bin loses (CO vs C2H4 loss: 0.036 Da apart).

Network (``FwdSpec``; numpy ``forward_numpy`` and torch ``_torch_net`` compute the same)
-------------------------------------------------------------------------------------------
h = EmbeddingBag(fp, sum) + desc @ Wd + meta branch (Linear(20, MH) -> GELU -> Linear(MH, H));
h = GELU(LN(h)); ``fwd_blocks`` residual blocks h += Dropout(GELU(FiLM(LN(h)) @ W + b)) with
FiLM (1 + gamma, beta) from the meta hidden layer; LN; one linear layer to five heads of
``fwd_n_bins``: forward intensity f, reverse intensity g (indexed by neutral loss
l = P - n, P = precursor bin), gate s, forward defect df and reverse loss defect dl.
Bidirectional output (NEIMS): I_n = relu(sigmoid(s_n) f_n + (1 - sigmoid(s_n)) g_{P-n}),
zero for n > P; defect D_n = sigmoid(s_n) 0.1 df_n + (1 - sigmoid(s_n)) (rP - 0.1 dl_{P-n})
with rP the precursor's own defect (exact: m/z = precursor - loss).

Training (``train``, torch, GPU): sampling weights per spectrum = library share
(``fwd_train_lib_shares``) x 1 / sqrt(spectra of the structure in that library) x
``fwd_train_np_boost`` for NP-tier structures; loss = 1 - cosine(I, target) + ``fwd_defect_weight``
x intensity-weighted Huber of the defect error in units of 0.01 Da. Structures with
hash(ik14) % ``fwd_val_mod`` == 0 are held out for the monitoring loss.

Score (``similarity``): cosine of I and the query vector, each bin product multiplied by
exp(-(D - Dq)^2 / (2 sigma^2)) (sigma = ``fwd_sigma_da``; 0 = plain binned cosine); a
candidate's score is the mean over the molecule's spectra (``score``, ``score_lists``).
Exported weights: ``.npz`` with float16 arrays and ``spec_json``; no pickles. Inference runs
on torch (cuda) when available, else numpy (CPU fallback), under a time budget.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import logging
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np
import pandas as pd

from . import paths
from .adducts import TEST_ADDUCT_NAMES
from .config import Config

__all__ = [
    "FWD_VERSION",
    "DESC_FIELDS",
    "META_FIELDS",
    "INSTRUMENT_FAMILIES",
    "FwdSpec",
    "StructFeats",
    "QuerySpectra",
    "struct_features",
    "meta_matrix",
    "bin_spectra",
    "random_params",
    "forward_numpy",
    "similarity",
    "FwdModel",
    "get_model",
    "score",
    "score_lists",
    "train",
    "export_npz",
]

log = logging.getLogger(__name__)

FWD_VERSION = 1
INSTRUMENT_FAMILIES: tuple[str, ...] = ("timstof", "qtof", "orbitrap", "other")
N_ADDUCTS = len(TEST_ADDUCT_NAMES) + 1
ADDUCT_OTHER = len(TEST_ADDUCT_NAMES)
DEF_SCALE = 0.1          # defect heads predict defect / DEF_SCALE (Da)
HUBER_UNIT = 0.01        # defect loss unit (Da)
N_HEADS = 5
ELEMENTS = ("C", "H", "N", "O", "P", "S", "F", "Cl", "Br", "I")
DESC_FIELDS: tuple[str, ...] = (
    "C/50", "H/100", "N/10", "O/20", "P/2", "S/4", "F/10", "Cl/5", "Br/3", "I/3",
    "other_heavy/3", "heavy/100", "rings/10", "aromatic/30", "mono_mass/1000", "charge")
_DESC_SCALE = np.array([50, 100, 10, 20, 2, 4, 10, 5, 3, 3, 3, 100, 10, 30, 1000, 1],
                       dtype=np.float64)
META_FIELDS: tuple[str, ...] = (
    tuple(f"adduct={a}" for a in TEST_ADDUCT_NAMES) + ("adduct=other", "positive", "ce",
                                                       "ce_missing", "ce_merged")
    + tuple(f"inst={f}" for f in INSTRUMENT_FAMILIES) + ("precursor_mz",))
_MF = {f: i for i, f in enumerate(META_FIELDS)}


# ======================================================================================
# Specification
# ======================================================================================


@dataclass(frozen=True)
class FwdSpec:
    n_bins: int = 1500
    bin_scale: float = 1.0005
    fp_bits: int = 4096
    fp_radius: int = 2
    hidden: int = 1536
    n_blocks: int = 4
    meta_hidden: int = 128
    dropout: float = 0.2
    version: int = FWD_VERSION
    desc_fields: tuple = DESC_FIELDS
    meta_fields: tuple = META_FIELDS

    @property
    def n_desc(self) -> int:
        return len(self.desc_fields)

    @property
    def n_meta(self) -> int:
        return len(self.meta_fields)

    @classmethod
    def from_config(cls, cfg: Config | None = None, **over: Any) -> "FwdSpec":
        cfg = cfg or Config()
        d = dict(n_bins=cfg.fwd_n_bins, bin_scale=cfg.fwd_bin_scale, fp_bits=cfg.fwd_fp_bits,
                 fp_radius=cfg.fwd_fp_radius, hidden=cfg.fwd_hidden, n_blocks=cfg.fwd_blocks,
                 meta_hidden=cfg.fwd_meta_hidden, dropout=cfg.fwd_dropout)
        d.update(over)
        return cls(**d)

    def to_json(self, extra: Mapping[str, Any] | None = None) -> str:
        d = dataclasses.asdict(self)
        d["desc_fields"] = list(self.desc_fields)
        d["meta_fields"] = list(self.meta_fields)
        return json.dumps({"spec": d, "info": dict(extra or {})}, sort_keys=True, default=str)

    @classmethod
    def from_json(cls, text: str) -> tuple["FwdSpec", dict]:
        obj = json.loads(text)
        d = dict(obj["spec"])
        d["desc_fields"] = tuple(d["desc_fields"])
        d["meta_fields"] = tuple(d["meta_fields"])
        return cls(**d), dict(obj.get("info", {}))

    def check(self) -> None:
        if tuple(self.desc_fields) != DESC_FIELDS or tuple(self.meta_fields) != META_FIELDS:
            raise ValueError("model was trained with other input fields than this code")


# ======================================================================================
# Structure features
# ======================================================================================


@dataclass
class StructFeats:
    """Sparse Morgan counts (CSR: ``off`` int64 n + 1, ``idx`` int32, ``val`` float32 =
    log1p(count)), ``desc`` float32 (n, 16) and ``ok`` bool (n,)."""

    off: np.ndarray
    idx: np.ndarray
    val: np.ndarray
    desc: np.ndarray
    ok: np.ndarray

    def __len__(self) -> int:
        return len(self.ok)

    def take(self, rows: np.ndarray) -> "StructFeats":
        rows = np.asarray(rows, np.int64)
        lo, hi = self.off[rows], self.off[rows + 1]
        ln = hi - lo
        off = np.concatenate([[0], np.cumsum(ln)]).astype(np.int64)
        sel = _segments(lo, ln)
        return StructFeats(off, self.idx[sel], self.val[sel], self.desc[rows], self.ok[rows])

    def save(self, path: Path | str, **extra: np.ndarray) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        np.savez(p, off=self.off, idx=self.idx, val=self.val, desc=self.desc, ok=self.ok,
                 **extra)
        return p

    @classmethod
    def load(cls, path: Path | str) -> "StructFeats":
        with np.load(path, allow_pickle=False) as z:
            return cls(z["off"].astype(np.int64), z["idx"].astype(np.int32),
                       z["val"].astype(np.float32), z["desc"].astype(np.float32),
                       z["ok"].astype(bool))

    @classmethod
    def concat(cls, parts: Sequence["StructFeats"]) -> "StructFeats":
        offs, base = [np.zeros(1, np.int64)], 0
        for p in parts:
            offs.append(p.off[1:] + base)
            base += int(p.off[-1])
        return cls(np.concatenate(offs), np.concatenate([p.idx for p in parts]),
                   np.concatenate([p.val for p in parts]),
                   np.concatenate([p.desc for p in parts]).reshape(-1, len(DESC_FIELDS)),
                   np.concatenate([p.ok for p in parts]))


def _segments(starts: np.ndarray, lengths: np.ndarray) -> np.ndarray:
    """Concatenated ranges [s, s + l) as one int64 index array."""
    lengths = np.asarray(lengths, np.int64)
    tot = int(lengths.sum())
    if tot == 0:
        return np.zeros(0, np.int64)
    rep = np.repeat(np.asarray(starts, np.int64) - np.concatenate([[0], np.cumsum(lengths)[:-1]]),
                    lengths)
    return np.arange(tot, dtype=np.int64) + rep


def _struct_chunk(args: tuple) -> dict[str, Any]:
    from rdkit import Chem, rdBase  # noqa: PLC0415
    from rdkit.Chem import rdFingerprintGenerator, rdMolDescriptors  # noqa: PLC0415

    from .chem import fp_mol  # noqa: PLC0415

    smiles, radius, n_bits = args
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=int(radius), fpSize=int(n_bits),
                                                    includeChirality=False)
    n = len(smiles)
    lens = np.zeros(n, np.int64)
    idx_parts: list[np.ndarray] = []
    val_parts: list[np.ndarray] = []
    desc = np.zeros((n, len(DESC_FIELDS)), np.float32)
    ok = np.zeros(n, bool)
    el = {e: i for i, e in enumerate(ELEMENTS)}
    for i, s in enumerate(smiles):
        if not isinstance(s, str) or not s:
            continue
        with rdBase.BlockLogs():
            try:
                mol = fp_mol(s)
                if mol is None or mol.GetNumAtoms() == 0:
                    continue
                cnt = gen.GetCountFingerprintAsNumPy(mol)
                nz = np.flatnonzero(cnt)
                counts = np.zeros(len(DESC_FIELDS), np.float64)
                heavy = arom = 0
                for a in mol.GetAtoms():
                    sym = a.GetSymbol()
                    counts[1] += a.GetTotalNumHs()
                    if a.GetAtomicNum() == 1:
                        counts[1] += 1
                        continue
                    heavy += 1
                    arom += int(a.GetIsAromatic())
                    if sym in el:
                        counts[el[sym]] += 1
                    else:
                        counts[10] += 1
                counts[11] = heavy
                counts[12] = rdMolDescriptors.CalcNumRings(mol)
                counts[13] = arom
                counts[14] = rdMolDescriptors.CalcExactMolWt(mol)
                counts[15] = Chem.GetFormalCharge(mol)
            except Exception:  # noqa: BLE001
                continue
        idx_parts.append(nz.astype(np.int32))
        val_parts.append(np.log1p(cnt[nz].astype(np.float32)))
        lens[i] = len(nz)
        desc[i] = (counts / _DESC_SCALE).astype(np.float32)
        ok[i] = True
    off = np.concatenate([[0], np.cumsum(lens)]).astype(np.int64)
    idx = np.concatenate(idx_parts) if idx_parts else np.zeros(0, np.int32)
    val = np.concatenate(val_parts) if val_parts else np.zeros(0, np.float32)
    return {"off": off, "idx": idx, "val": val, "desc": desc, "ok": ok}


def struct_features(smiles: Iterable[str | None], cfg: Config | None = None, n_jobs: int = 1,
                    chunk_size: int = 2000, spec: FwdSpec | None = None) -> StructFeats:
    """Structure inputs for SMILES, in order (failed rows: ``ok`` False, no bits)."""
    from .chem import parallel_map  # noqa: PLC0415

    cfg = cfg or Config()
    radius = spec.fp_radius if spec is not None else cfg.fwd_fp_radius
    n_bits = spec.fp_bits if spec is not None else cfg.fwd_fp_bits
    items = list(smiles)
    chunks = [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)] or [[]]
    parts = parallel_map(_struct_chunk, [(c, radius, n_bits) for c in chunks], n_jobs)
    return StructFeats.concat([StructFeats(**p) for p in parts])


# ======================================================================================
# Spectrum condition and binning
# ======================================================================================


def meta_matrix(adduct_code: np.ndarray, polarity: np.ndarray, ce: np.ndarray,
                n_energies: np.ndarray, inst_code: np.ndarray, precursor_mz: np.ndarray
                ) -> np.ndarray:
    """Dense float32 (n, 20) spectrum condition (module docstring)."""
    n = len(precursor_mz)
    x = np.zeros((n, len(META_FIELDS)), np.float32)
    rows = np.arange(n)
    code = np.clip(np.asarray(adduct_code, np.int64), 0, ADDUCT_OTHER)
    x[rows, code] = 1.0
    x[:, _MF["positive"]] = np.asarray(polarity) > 0
    ce = np.asarray(ce, np.float64)
    ok = np.isfinite(ce)
    x[:, _MF["ce"]] = np.where(ok, ce, 0.0) / 100.0
    x[:, _MF["ce_missing"]] = ~ok
    x[:, _MF["ce_merged"]] = np.asarray(n_energies, np.float64) > 1
    inst = np.clip(np.asarray(inst_code, np.int64), 0, len(INSTRUMENT_FAMILIES) - 1)
    x[rows, _MF["inst=timstof"] + inst] = 1.0
    x[:, _MF["precursor_mz"]] = np.nan_to_num(np.asarray(precursor_mz, np.float64)) / 1000.0
    return x


def peak_bins(mz: np.ndarray, scale: float) -> tuple[np.ndarray, np.ndarray]:
    """(nominal bin int64, defect float64 in Da) per peak."""
    x = np.asarray(mz, np.float64) / scale
    b = np.rint(x)
    return b.astype(np.int64), x - b


def precursor_bins(precursor_mz: np.ndarray, scale: float) -> tuple[np.ndarray, np.ndarray]:
    """(precursor bin P int64, precursor defect rP float64) per spectrum."""
    p = np.nan_to_num(np.asarray(precursor_mz, np.float64), nan=0.0)
    return peak_bins(p, scale)


def bin_spectra(mz: np.ndarray, inten: np.ndarray, offsets: np.ndarray, n_bins: int,
                scale: float) -> tuple[np.ndarray, np.ndarray]:
    """Dense (n, n_bins) float32: L2-normalised sqrt intensity per bin, and the
    intensity-weighted defect per bin (0 where empty)."""
    offsets = np.asarray(offsets, np.int64)
    n = len(offsets) - 1
    Q = np.zeros((n, n_bins), np.float64)
    R = np.zeros((n, n_bins), np.float64)
    if n == 0 or offsets[-1] == offsets[0]:
        return Q.astype(np.float32), R.astype(np.float32)
    mz = np.asarray(mz, np.float64)[offsets[0]:offsets[-1]]
    it = np.asarray(inten, np.float64)[offsets[0]:offsets[-1]]
    row = np.repeat(np.arange(n), np.diff(offsets))
    b, r = peak_bins(mz, scale)
    keep = (b >= 0) & (b < n_bins) & np.isfinite(it) & (it > 0)
    row, b, r, it = row[keep], b[keep], r[keep], it[keep]
    np.add.at(Q, (row, b), it)
    np.add.at(R, (row, b), it * r)
    with np.errstate(invalid="ignore", divide="ignore"):
        D = np.where(Q > 0, R / np.where(Q > 0, Q, 1.0), 0.0)
    Q = np.sqrt(Q)
    nrm = np.linalg.norm(Q, axis=1, keepdims=True)
    Q = Q / np.where(nrm > 0, nrm, 1.0)
    return Q.astype(np.float32), D.astype(np.float32)


@dataclass
class QuerySpectra:
    """Binned query spectra plus their condition. ``mol`` int64: molecule index per
    spectrum into ``molecule_id``."""

    Q: np.ndarray            # (n, n_bins) float32
    D: np.ndarray            # (n, n_bins) float32
    meta: np.ndarray         # (n, 20) float32
    prec: np.ndarray         # (n,) float64
    inst: np.ndarray         # (n,) int8
    mol: np.ndarray          # (n,) int64
    molecule_id: np.ndarray  # (n_mol,) object
    n_peaks: np.ndarray      # (n,) int64

    def __len__(self) -> int:
        return len(self.prec)

    @classmethod
    def from_arrays(cls, mz, inten, off, prec, ce, ne, add, pol, inst, mol, molecule_id,
                    spec: FwdSpec) -> "QuerySpectra":
        Q, D = bin_spectra(mz, inten, off, spec.n_bins, spec.bin_scale)
        meta = meta_matrix(add, pol, ce, ne, inst, prec)
        return cls(Q, D, meta, np.asarray(prec, np.float64), np.asarray(inst, np.int8),
                   np.asarray(mol, np.int64), np.asarray(molecule_id, dtype=object),
                   np.diff(np.asarray(off, np.int64)))

    @classmethod
    def from_pack(cls, d: Path | str, spec: FwdSpec) -> "QuerySpectra":
        """Encoder bundle evaluation pack (cleaned; positive-mode Enveda offset corrected)."""
        d = Path(d)
        a = {k: np.load(d / f"{k}.npy") for k in ("q_mz", "q_int", "q_off", "q_prec", "q_ce",
                                                  "q_ne", "q_add", "q_pol", "q_inst",
                                                  "q_mol")}
        mols = pd.read_parquet(d / "mol.parquet", columns=["molecule_id"])
        return cls.from_arrays(a["q_mz"], a["q_int"], a["q_off"], a["q_prec"], a["q_ce"],
                               a["q_ne"], a["q_add"], a["q_pol"], a["q_inst"], a["q_mol"],
                               mols["molecule_id"].astype(str).to_numpy(), spec)

    @classmethod
    def from_frame(cls, df: pd.DataFrame, spec: FwdSpec, cfg: Config | None = None
                   ) -> "QuerySpectra":
        """Test-schema frame (``ms2_mzs``, ``ms2_normalized_intensities``, ``precursor_mz``,
        ``adduct``, ``ionization_mode``, ``collision_energy_ev``, ``instrument_type``,
        optional ``molecule_id``), cleaned like the training spectra."""
        from .fpmodel import spectra_from_frame  # noqa: PLC0415

        cfg = cfg or Config()
        df = df.reset_index(drop=True)
        store, meta = spectra_from_frame(df, cfg)
        if "molecule_id" in df.columns:
            mid = df["molecule_id"].astype(str).to_numpy()
        else:
            mid = np.full(len(df), "m0", dtype=object)
        ids, mol = np.unique(mid, return_inverse=True)
        return cls.from_arrays(store.mz, store.intensity, store.offsets, meta.precursor_mz,
                               meta.collision_energy, meta.n_energies, meta.adduct_code,
                               meta.polarity, meta.instrument_code, mol, ids, spec)

    def with_instrument(self, family: str) -> "QuerySpectra":
        """Copy whose condition carries instrument ``family`` for every spectrum."""
        code = INSTRUMENT_FAMILIES.index(family)
        meta = self.meta.copy()
        meta[:, _MF["inst=timstof"]:_MF["inst=timstof"] + len(INSTRUMENT_FAMILIES)] = 0.0
        meta[:, _MF["inst=timstof"] + code] = 1.0
        return dataclasses.replace(self, meta=meta, inst=np.full(len(self), code, np.int8))


# ======================================================================================
# Parameters and the numpy forward pass
# ======================================================================================


def param_shapes(spec: FwdSpec) -> dict[str, tuple[int, ...]]:
    H, MH, N = spec.hidden, spec.meta_hidden, spec.n_bins
    s: dict[str, tuple[int, ...]] = {
        "emb": (spec.fp_bits, H), "desc_w": (spec.n_desc, H), "desc_b": (H,),
        "meta_w1": (spec.n_meta, MH), "meta_b1": (MH,), "meta_w2": (MH, H), "meta_b2": (H,),
        "ln0_g": (H,), "ln0_b": (H,)}
    for k in range(spec.n_blocks):
        s.update({f"blk{k}_lng": (H,), f"blk{k}_lnb": (H,), f"blk{k}_fw": (MH, 2 * H),
                  f"blk{k}_fb": (2 * H,), f"blk{k}_w": (H, H), f"blk{k}_b": (H,)})
    s.update({"lnf_g": (H,), "lnf_b": (H,), "out_w": (H, N_HEADS * N), "out_b": (N_HEADS * N,)})
    return s


def random_params(spec: FwdSpec, seed: int = 0) -> dict[str, np.ndarray]:
    """Initial parameters (also the torch initialisation)."""
    rng = np.random.default_rng(seed)
    out: dict[str, np.ndarray] = {}
    for name, shape in param_shapes(spec).items():
        if name.endswith(("_g", "_lng")):
            out[name] = np.ones(shape, np.float32)
        elif len(shape) == 1:
            out[name] = np.zeros(shape, np.float32)
        elif name == "emb":
            out[name] = (rng.standard_normal(shape) * 0.15).astype(np.float32)
        elif name.endswith("_fw"):
            out[name] = (rng.standard_normal(shape) * 0.01).astype(np.float32)
        else:
            out[name] = (rng.standard_normal(shape) / math.sqrt(shape[0])).astype(np.float32)
    out["out_w"][:, 3 * spec.n_bins:] *= 0.1    # defect heads start near 0.01 Da
    return out


def _ln(x: np.ndarray, g: np.ndarray, b: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    mu = x.mean(axis=-1, keepdims=True)
    var = ((x - mu) ** 2).mean(axis=-1, keepdims=True)
    return (x - mu) / np.sqrt(var + eps) * g + b


def _gelu(x: np.ndarray) -> np.ndarray:
    return 0.5 * x * (1.0 + np.tanh(0.7978845608028654 * (x + 0.044715 * x * x * x)))


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 + np.tanh(0.5 * x))


def _emb_sum(E: np.ndarray, sf: StructFeats, rows: np.ndarray) -> np.ndarray:
    """Sum of embedding rows weighted by log1p(count): sparse (n, fp_bits) @ E."""
    from scipy import sparse  # noqa: PLC0415

    rows = np.asarray(rows, np.int64)
    lo, hi = sf.off[rows], sf.off[rows + 1]
    ln = hi - lo
    sel = _segments(lo, ln)
    off = np.concatenate([[0], np.cumsum(ln)]).astype(np.int64)
    m = sparse.csr_matrix((sf.val[sel].astype(np.float32), sf.idx[sel].astype(np.int64), off),
                          shape=(len(rows), E.shape[0]))
    return np.asarray(m @ E, dtype=np.float32)


def combine_heads(out: np.ndarray, prec: np.ndarray, spec: FwdSpec
                  ) -> tuple[np.ndarray, np.ndarray]:
    """Five raw heads (n, 5N) -> (intensity (n, N), defect (n, N)), numpy."""
    N = spec.n_bins
    f, g, s, df, dl = (out[:, k * N:(k + 1) * N] for k in range(N_HEADS))
    P, rP = precursor_bins(prec, spec.bin_scale)
    n = np.arange(N)[None, :]
    lidx = P[:, None] - n
    valid = (lidx >= 0) & (lidx < N)
    li = np.clip(lidx, 0, N - 1)
    gr = np.take_along_axis(g, li, axis=1)
    dr = np.take_along_axis(dl, li, axis=1)
    gate = _sigmoid(s)
    inten = np.maximum(gate * f + (1.0 - gate) * gr, 0.0) * valid
    defect = gate * DEF_SCALE * df + (1.0 - gate) * (rP[:, None] - DEF_SCALE * dr)
    return inten.astype(np.float32), (defect * valid).astype(np.float32)


def forward_numpy(params: Mapping[str, np.ndarray], spec: FwdSpec, sf: StructFeats,
                  rows: np.ndarray, meta: np.ndarray, prec: np.ndarray
                  ) -> tuple[np.ndarray, np.ndarray]:
    """Predicted (intensity, defect), each (n, n_bins) float32, for structure rows ``rows``
    of ``sf`` under conditions ``meta`` / ``prec`` (one per row)."""
    p = params
    rows = np.asarray(rows, np.int64)
    h = _emb_sum(p["emb"], sf, rows)
    h = h + sf.desc[rows] @ p["desc_w"] + p["desc_b"]
    mh = _gelu(meta.astype(np.float32) @ p["meta_w1"] + p["meta_b1"])
    h = h + mh @ p["meta_w2"] + p["meta_b2"]
    h = _gelu(_ln(h, p["ln0_g"], p["ln0_b"]))
    H = spec.hidden
    for k in range(spec.n_blocks):
        film = mh @ p[f"blk{k}_fw"] + p[f"blk{k}_fb"]
        z = _ln(h, p[f"blk{k}_lng"], p[f"blk{k}_lnb"])
        z = z * (1.0 + film[:, :H]) + film[:, H:]
        h = h + _gelu(z @ p[f"blk{k}_w"] + p[f"blk{k}_b"])
    z = _ln(h, p["lnf_g"], p["lnf_b"])
    out = z @ p["out_w"] + p["out_b"]
    return combine_heads(out, prec, spec)


def similarity(I: np.ndarray, D: np.ndarray, Q: np.ndarray, Dq: np.ndarray,
               sigmas: Sequence[float] = (0.0,)) -> np.ndarray:
    """(n, len(sigmas)) similarity of predictions and queries (row-paired). sigma 0 = plain
    cosine of the binned vectors; else each bin product is multiplied by the Gaussian of the
    defect difference (Da)."""
    In = np.linalg.norm(I, axis=1)
    Qn = np.linalg.norm(Q, axis=1)
    den = np.where((In > 0) & (Qn > 0), In * Qn, np.inf)
    prod = I * Q
    out = np.zeros((len(I), len(sigmas)), np.float32)
    for j, s in enumerate(sigmas):
        if s and s > 0:
            w = np.exp(-((D - Dq) ** 2) / (2.0 * s * s))
            out[:, j] = (prod * w).sum(axis=1) / den
        else:
            out[:, j] = prod.sum(axis=1) / den
    return out


# ======================================================================================
# Torch network (training and GPU inference)
# ======================================================================================


def _torch():
    import torch  # noqa: PLC0415

    return torch


def _torch_net(spec: FwdSpec, params: Mapping[str, np.ndarray] | None = None):
    torch = _torch()
    nn = torch.nn
    F = torch.nn.functional

    class FwdNet(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            init = params if params is not None else random_params(spec, 0)
            self.p = nn.ParameterDict({k: nn.Parameter(torch.tensor(np.asarray(v, np.float32)))
                                       for k, v in init.items()})
            self.spec = spec
            self.drop = nn.Dropout(spec.dropout)

        def hidden(self, idx, offs, psw, desc, meta):
            p = self.p
            h = F.embedding_bag(idx, p["emb"], offs, mode="sum", per_sample_weights=psw)
            h = h + desc @ p["desc_w"] + p["desc_b"]
            mh = F.gelu(meta @ p["meta_w1"] + p["meta_b1"], approximate="tanh")
            h = h + mh @ p["meta_w2"] + p["meta_b2"]
            H = spec.hidden
            h = F.gelu(F.layer_norm(h, (H,), p["ln0_g"], p["ln0_b"]), approximate="tanh")
            for k in range(spec.n_blocks):
                film = mh @ p[f"blk{k}_fw"] + p[f"blk{k}_fb"]
                z = F.layer_norm(h, (H,), p[f"blk{k}_lng"], p[f"blk{k}_lnb"])
                z = z * (1.0 + film[:, :H]) + film[:, H:]
                h = h + self.drop(F.gelu(z @ p[f"blk{k}_w"] + p[f"blk{k}_b"],
                                         approximate="tanh"))
            z = F.layer_norm(h, (H,), p["lnf_g"], p["lnf_b"])
            return z @ p["out_w"] + p["out_b"]

        def forward(self, idx, offs, psw, desc, meta, prec):
            out = self.hidden(idx, offs, psw, desc, meta).float()
            return torch_combine(out, prec, spec)

    return FwdNet()


def torch_combine(out, prec, spec: FwdSpec):
    """Torch version of ``combine_heads`` (prec float64 tensor)."""
    torch = _torch()
    N = spec.n_bins
    f, g, s, df, dl = (out[:, k * N:(k + 1) * N] for k in range(N_HEADS))
    x = prec.double() / spec.bin_scale
    P = torch.round(x)
    rP = (x - P).float()
    n = torch.arange(N, device=out.device)
    lidx = P.long()[:, None] - n[None, :]
    valid = (lidx >= 0) & (lidx < N)
    li = lidx.clamp(0, N - 1)
    gr = torch.gather(g, 1, li)
    dr = torch.gather(dl, 1, li)
    gate = torch.sigmoid(s)
    inten = torch.relu(gate * f + (1.0 - gate) * gr) * valid
    defect = (gate * DEF_SCALE * df + (1.0 - gate) * (rP[:, None] - DEF_SCALE * dr)) * valid
    return inten, defect


def export_npz(net, spec: FwdSpec, path: Path | str, info: Mapping[str, Any] | None = None,
               dtype: str = "float16") -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    arrays = {k: v.detach().float().cpu().numpy().astype(dtype) for k, v in net.p.items()}
    np.savez(p, spec_json=np.array(spec.to_json(info)), **arrays)
    return p


def _torch_batch(sf: StructFeats, rows: np.ndarray, meta: np.ndarray, prec: np.ndarray,
                 device: str):
    torch = _torch()
    rows = np.asarray(rows, np.int64)
    lo, hi = sf.off[rows], sf.off[rows + 1]
    ln = hi - lo
    sel = _segments(lo, ln)
    offs = np.concatenate([[0], np.cumsum(ln)[:-1]]).astype(np.int64)
    t = lambda a, dt: torch.as_tensor(np.ascontiguousarray(a), dtype=dt, device=device)  # noqa: E731
    return (t(sf.idx[sel], torch.int64), t(offs, torch.int64), t(sf.val[sel], torch.float32),
            t(sf.desc[rows], torch.float32), t(meta, torch.float32), t(prec, torch.float64))


# ======================================================================================
# Model wrapper and scoring
# ======================================================================================


def resolve_device(device: str | None) -> str:
    """"cuda" when asked for and available ("auto" picks it when present), else "cpu"
    (numpy backend)."""
    d = (device or "auto").lower()
    if d == "cpu" or d == "numpy":
        return "cpu"
    try:
        torch = _torch()
        if torch.cuda.is_available():
            return "cuda"
    except Exception:  # noqa: BLE001
        pass
    return "cpu"


class FwdModel:
    """Exported forward model (``.npz``); predicts with torch on cuda, else numpy."""

    def __init__(self, params: Mapping[str, np.ndarray], spec: FwdSpec,
                 info: Mapping[str, Any] | None = None, device: str = "auto") -> None:
        spec.check()
        self.params = {k: np.asarray(v, np.float32) for k, v in params.items()}
        self.spec = spec
        self.info = dict(info or {})
        self.device = resolve_device(device)
        self._net = None

    @classmethod
    def load(cls, path: Path | str, device: str = "auto") -> "FwdModel":
        with np.load(path, allow_pickle=False) as z:
            spec, info = FwdSpec.from_json(str(z["spec_json"]))
            params = {k: z[k] for k in z.files if k != "spec_json"}
        return cls(params, spec, info, device)

    def _torch_net(self):
        if self._net is None:
            torch = _torch()
            net = _torch_net(self.spec, self.params).to(self.device)
            net.eval()
            self._net = net
            torch.set_grad_enabled(False)
        return self._net

    def predict(self, sf: StructFeats, rows: np.ndarray, meta: np.ndarray, prec: np.ndarray
                ) -> tuple[np.ndarray, np.ndarray]:
        """(intensity, defect) (n, n_bins) for one batch."""
        if self.device == "cuda":
            torch = _torch()
            net = self._torch_net()
            with torch.no_grad():
                b = _torch_batch(sf, rows, meta, prec, self.device)
                I, D = net(*b)
            return I.float().cpu().numpy(), D.float().cpu().numpy()
        return forward_numpy(self.params, self.spec, sf, rows, meta, prec)

    def score_pairs(self, sf: StructFeats, struct_rows: np.ndarray, qs: QuerySpectra,
                    q_rows: np.ndarray, sigmas: Sequence[float] = (0.0,), batch: int = 4096,
                    deadline: float | None = None) -> np.ndarray:
        """(n_pairs, len(sigmas)) similarity of structure ``struct_rows[i]`` to query
        ``q_rows[i]``; NaN rows for structures that failed featurisation or after
        ``deadline`` (time.monotonic())."""
        struct_rows = np.asarray(struct_rows, np.int64)
        q_rows = np.asarray(q_rows, np.int64)
        out = np.full((len(struct_rows), len(sigmas)), np.nan, np.float32)
        if self.device == "cpu":
            batch = min(batch, 512)
        for s in range(0, len(struct_rows), batch):
            if deadline is not None and time.monotonic() > deadline:
                log.warning("fwd: time budget reached after %d of %d pairs", s,
                            len(struct_rows))
                break
            sr, qr = struct_rows[s:s + batch], q_rows[s:s + batch]
            I, D = self.predict(sf, sr, qs.meta[qr], qs.prec[qr])
            sim = similarity(I, D, qs.Q[qr], qs.D[qr], sigmas)
            sim[~sf.ok[sr]] = np.nan
            sim[qs.n_peaks[qr] == 0] = np.nan
            out[s:s + batch] = sim
        return out


_MODEL_CACHE: dict[tuple[str, str], FwdModel] = {}


def model_path(cfg: Config) -> Path:
    p = Path(cfg.fwd_model_path)
    return p if p.is_absolute() else paths.MODELS / p


def get_model(cfg: Config | None = None) -> FwdModel:
    """Cached ``FwdModel`` of ``cfg.fwd_model_path`` (relative = under MODELS)."""
    cfg = cfg or Config()
    key = (str(model_path(cfg)), cfg.fwd_device)
    if key not in _MODEL_CACHE:
        _MODEL_CACHE[key] = FwdModel.load(model_path(cfg), cfg.fwd_device)
    return _MODEL_CACHE[key]


def _queries(query_spectra: Any, spec: FwdSpec, cfg: Config) -> QuerySpectra:
    if isinstance(query_spectra, QuerySpectra):
        return query_spectra
    if isinstance(query_spectra, pd.DataFrame):
        return QuerySpectra.from_frame(query_spectra, spec, cfg)
    rows = []
    for q in query_spectra:
        q = dict(q)
        rows.append({
            "ms2_mzs": list(q.get("ms2_mzs", q.get("mz", []))),
            "ms2_normalized_intensities": list(q.get("ms2_normalized_intensities",
                                                     q.get("intensity", []))),
            "precursor_mz": q["precursor_mz"], "adduct": q.get("adduct", "[M+H]+"),
            "ionization_mode": q.get("ionization_mode", "positive"),
            "collision_energy_ev": q.get("collision_energy_ev",
                                         [q["collision_energy"]] if q.get("collision_energy")
                                         is not None else []),
            "instrument_type": q.get("instrument_type", "timsTOF"),
            "molecule_id": str(q.get("molecule_id", "m0"))})
    return QuerySpectra.from_frame(pd.DataFrame(rows), spec, cfg)


def _apply_inst(qs: QuerySpectra, inst: str) -> QuerySpectra:
    if not inst or inst == "measured":
        return qs
    return qs.with_instrument(inst)


def score(candidate_smiles_list: Sequence[str], query_spectra: Any,
          model: FwdModel | None = None, cfg: Config | None = None,
          sigma: float | None = None) -> np.ndarray:
    """Forward-model score of each candidate against one molecule's query spectra.

    ``query_spectra``: a test-schema DataFrame (rows = the molecule's spectra), a list of
    dicts (``mz``, ``intensity``, ``precursor_mz``, ``adduct``, ``ionization_mode``,
    ``collision_energy``, ``instrument_type``) or a ``QuerySpectra``. Returns float32
    (n_candidates,): the mean similarity over the spectra (NaN where the SMILES fails).
    All spectra are treated as one molecule.
    """
    cfg = cfg or Config()
    model = model or get_model(cfg)
    qs = _apply_inst(_queries(query_spectra, model.spec, cfg), cfg.fwd_inst)
    sf = struct_features(list(candidate_smiles_list), cfg, spec=model.spec)
    n, m = len(sf), len(qs)
    if n == 0 or m == 0:
        return np.full(n, np.nan, np.float32)
    srow = np.repeat(np.arange(n), m)
    qrow = np.tile(np.arange(m), n)
    s = sigma if sigma is not None else cfg.fwd_sigma_da
    sim = model.score_pairs(sf, srow, qs, qrow, (s,), cfg.fwd_batch)[:, 0].reshape(n, m)
    ok = np.isfinite(sim)
    cnt = ok.sum(axis=1)
    tot = np.where(ok, sim, 0.0).sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan).astype(np.float32)


def score_lists(cands: pd.DataFrame, spectra: pd.DataFrame, model: FwdModel | None = None,
                cfg: Config | None = None, time_budget_s: float | None = None,
                sigmas: Sequence[float] | None = None, n_jobs: int = 1) -> np.ndarray:
    """Scores for many molecules at once: ``cands`` (molecule_id, smiles) rows against the
    spectra of their molecule in ``spectra`` (test schema with molecule_id). Returns float32
    (len(cands),) or (len(cands), len(sigmas)) when ``sigmas`` is given; NaN where a
    candidate fails, its molecule has no spectra, or the time budget ran out."""
    t0 = time.monotonic()
    cfg = cfg or Config()
    model = model or get_model(cfg)
    budget = cfg.fwd_time_budget_s if time_budget_s is None else time_budget_s
    deadline = t0 + budget if budget and budget > 0 else None
    sig = tuple(sigmas) if sigmas is not None else (cfg.fwd_sigma_da,)
    out = np.full((len(cands), len(sig)), np.nan, np.float32)
    if len(cands) == 0 or len(spectra) == 0:
        return out if sigmas is not None else out[:, 0]
    qs = _apply_inst(QuerySpectra.from_frame(spectra, model.spec, cfg), cfg.fwd_inst)
    smiles = cands["smiles"].astype(str).to_numpy()
    uniq, inv = np.unique(smiles, return_inverse=True)
    sf = struct_features(list(uniq), cfg, n_jobs=n_jobs, spec=model.spec)
    code = {m: i for i, m in enumerate(qs.molecule_id)}
    cm = np.array([code.get(str(m), -1) for m in cands["molecule_id"]], np.int64)
    order = np.argsort(qs.mol, kind="stable")
    cnt = np.bincount(qs.mol, minlength=len(qs.molecule_id))
    start = np.concatenate([[0], np.cumsum(cnt)[:-1]])
    has = cm >= 0
    cidx = np.flatnonzero(has)
    m_of = cm[cidx]
    ln = cnt[m_of]
    pair_c = np.repeat(cidx, ln)
    pair_q = order[_segments(start[m_of], ln)]
    sim = model.score_pairs(sf, inv[pair_c], qs, pair_q, sig, cfg.fwd_batch, deadline)
    df = pd.DataFrame(sim, columns=[f"s{j}" for j in range(len(sig))])
    df["c"] = pair_c
    agg = df.groupby("c").mean()      # NaN pairs are skipped; all-NaN stays NaN
    out[agg.index.to_numpy()] = agg.to_numpy(np.float32)
    return out if sigmas is not None else out[:, 0]


# ======================================================================================
# Training (torch)
# ======================================================================================


def _hash_mod(keys: Sequence[str], mod: int, salt: str = "fwdval") -> np.ndarray:
    out = np.empty(len(keys), np.int64)
    for i, k in enumerate(keys):
        out[i] = int.from_bytes(hashlib.sha1(f"{salt}|{k}".encode()).digest()[:8], "big") % mod
    return out


def sampling_weights(spec_lib: np.ndarray, spec_struct: np.ndarray, lib_names: Sequence[str],
                     struct_in_np: np.ndarray, cfg: Config) -> np.ndarray:
    """Per-spectrum sampling weight (sums to 1 over spectra with positive weight)."""
    shares = {str(k): float(v) for k, v in cfg.fwd_train_lib_shares}
    lib = np.asarray(spec_lib, np.int64)
    st = np.asarray(spec_struct, np.int64)
    key = lib * (int(st.max()) + 1 if len(st) else 1) + st
    _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    w = 1.0 / np.sqrt(cnt[inv].astype(np.float64))
    w = w * np.where(np.asarray(struct_in_np, bool)[st], cfg.fwd_train_np_boost, 1.0)
    out = np.zeros(len(lib), np.float64)
    for code, name in enumerate(lib_names):
        m = lib == code
        tot = w[m].sum()
        if tot > 0 and shares.get(str(name), 0.0) > 0:
            out[m] = w[m] / tot * shares[str(name)]
    s = out.sum()
    return out / s if s > 0 else out


class _DeviceData:
    """Training arrays on the device and the batch builder."""

    def __init__(self, arrays: Mapping[str, np.ndarray], sf: StructFeats, weights: np.ndarray,
                 spec: FwdSpec, device: str) -> None:
        torch = _torch()
        self.torch = torch
        self.dev = device
        self.spec = spec
        mz = np.asarray(arrays["spec_mz"], np.float64)
        b, r = peak_bins(mz, spec.bin_scale)
        it = np.asarray(arrays["spec_int"], np.float32)
        bad = (b < 0) | (b >= spec.n_bins) | ~np.isfinite(it) | (it <= 0)
        b[bad] = 0
        it = np.where(bad, 0.0, it).astype(np.float16)
        t = lambda a, dt: torch.as_tensor(np.ascontiguousarray(a), dtype=dt, device=device)  # noqa: E731
        self.pk_bin = t(b.astype(np.int32), torch.int32)
        self.pk_r = t(r.astype(np.float16), torch.float16)
        self.pk_it = t(it, torch.float16)
        del mz, b, r, it
        self.off = t(arrays["spec_off"], torch.int64)
        self.struct = t(arrays["spec_struct"], torch.int64)
        self.prec = t(arrays["spec_prec"], torch.float64)
        meta = meta_matrix(arrays["spec_add"], arrays["spec_pol"], arrays["spec_ce"],
                           arrays["spec_ne"], arrays["spec_inst"], arrays["spec_prec"])
        self.meta = t(meta.astype(np.float16), torch.float16)
        self.st_off = t(sf.off, torch.int64)
        self.st_idx = t(sf.idx.astype(np.int64), torch.int64)
        self.st_val = t(sf.val, torch.float32)
        self.st_desc = t(sf.desc, torch.float32)
        cum = np.cumsum(np.asarray(weights, np.float64))
        self.cum = t(cum / cum[-1], torch.float64)

    def _seg(self, starts, lengths):
        torch = self.torch
        tot = int(lengths.sum().item())
        csum = torch.cumsum(lengths, 0)
        rep = torch.repeat_interleave(starts - (csum - lengths), lengths)
        return torch.arange(tot, device=self.dev) + rep

    def sample(self, B: int, gen) -> Any:
        torch = self.torch
        u = torch.rand(B, generator=gen, device=self.dev, dtype=torch.float64)
        return torch.searchsorted(self.cum, u).clamp_max(len(self.cum) - 1)

    def batch(self, s):
        """Inputs and targets for spectrum rows ``s`` (int64 tensor)."""
        torch = self.torch
        N = self.spec.n_bins
        B = len(s)
        st = self.off[s]
        ln = self.off[s + 1] - st
        pk = self._seg(st, ln)
        rows = torch.repeat_interleave(torch.arange(B, device=self.dev), ln)
        flat = rows * N + self.pk_bin[pk].long()
        it = self.pk_it[pk].float()
        T = torch.zeros(B * N, device=self.dev).index_add_(0, flat, it).view(B, N)
        R = torch.zeros(B * N, device=self.dev).index_add_(0, flat, it * self.pk_r[pk].float())
        R = R.view(B, N)
        Dt = torch.where(T > 0, R / T.clamp_min(1e-12), torch.zeros_like(R))
        sid = self.struct[s]
        so = self.st_off[sid]
        sl = self.st_off[sid + 1] - so
        sel = self._seg(so, sl)
        offs = torch.cumsum(sl, 0) - sl
        x = (self.st_idx[sel], offs, self.st_val[sel], self.st_desc[sid], self.meta[s].float(),
             self.prec[s])
        return x, T, Dt


def fwd_loss(I, D, T, Dt, defect_weight: float):
    """(mean loss, mean cosine) of predictions vs targets (raw summed intensities T)."""
    torch = _torch()
    t = torch.sqrt(T)
    t = t / t.norm(dim=1, keepdim=True).clamp_min(1e-12)
    cos = (I * t).sum(1) / I.norm(dim=1).clamp_min(1e-8)
    share = T / T.sum(1, keepdim=True).clamp_min(1e-12)
    err = (D - Dt) / HUBER_UNIT
    hub = torch.nn.functional.huber_loss(err, torch.zeros_like(err), reduction="none", delta=1.0)
    ldef = (share * hub).sum(1)
    return (1.0 - cos + defect_weight * ldef).mean(), cos.mean(), ldef.mean()


def train(arrays: Mapping[str, np.ndarray], sf: StructFeats, train_mask: np.ndarray,
          val_rows: np.ndarray, weights: np.ndarray, out_dir: Path | str,
          cfg: Config | None = None, spec: FwdSpec | None = None, device: str = "cuda",
          minutes: float | None = None, max_steps: int | None = None,
          info: Mapping[str, Any] | None = None) -> Path:
    """Train on the spectrum arrays (bundle layout: spec_mz, spec_int, spec_off, spec_prec,
    spec_ce, spec_ne, spec_add, spec_pol, spec_inst, spec_struct) with structure features
    ``sf`` (row = spec_struct). ``train_mask`` selects sampleable spectra (weights are
    zeroed elsewhere), ``val_rows`` are monitoring spectra. Writes ``fwd_model.npz``,
    ``train_log.csv`` and ``summary.json`` to ``out_dir``; returns the model path."""
    torch = _torch()
    cfg = cfg or Config()
    spec = spec or FwdSpec.from_config(cfg)
    out = paths.ensure_dir(out_dir)
    minutes = cfg.fwd_train_minutes if minutes is None else minutes
    max_steps = cfg.fwd_train_max_steps if max_steps is None else max_steps
    torch.manual_seed(cfg.seed)
    if device == "cpu" and cfg.fwd_train_threads > 0:
        torch.set_num_threads(cfg.fwd_train_threads)   # shared machine: fewer threads are faster
    gen = torch.Generator(device=device)
    gen.manual_seed(cfg.seed)
    w = np.where(np.asarray(train_mask, bool), np.asarray(weights, np.float64), 0.0)
    data = _DeviceData(arrays, sf, w, spec, device)
    net = _torch_net(spec, random_params(spec, cfg.seed % (2 ** 31))).to(device)
    decay = [p for k, p in net.p.items() if p.ndim == 2 and k != "emb"]
    other = [p for k, p in net.p.items() if not (p.ndim == 2 and k != "emb")]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": cfg.fwd_train_wd},
                             {"params": other, "weight_decay": 0.0}], lr=cfg.fwd_train_lr)
    use_amp = device == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)
    B = cfg.fwd_train_batch
    val_rows = np.asarray(val_rows, np.int64)
    vbatches = [torch.as_tensor(val_rows[i:i + B], device=device)
                for i in range(0, len(val_rows), B)]

    def lr_at(step: int, total: int) -> float:
        if step < cfg.fwd_train_warmup:
            return cfg.fwd_train_lr * (step + 1) / cfg.fwd_train_warmup
        frac = min(1.0, (step - cfg.fwd_train_warmup) / max(1, total - cfg.fwd_train_warmup))
        return cfg.fwd_train_lr * (0.02 + 0.98 * 0.5 * (1.0 + math.cos(math.pi * frac)))

    def validate() -> dict[str, float]:
        net.eval()
        tot = {"loss": 0.0, "cos": 0.0, "def": 0.0}
        n = 0
        with torch.no_grad():
            for vb in vbatches:
                x, T, Dt = data.batch(vb)
                with torch.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                    I, D = net(*x)
                loss, cos, ld = fwd_loss(I.float(), D.float(), T, Dt, cfg.fwd_defect_weight)
                k = len(vb)
                tot["loss"] += float(loss) * k
                tot["cos"] += float(cos) * k
                tot["def"] += float(ld) * k
                n += k
        net.train()
        return {k: v / max(n, 1) for k, v in tot.items()}

    t0 = time.time()
    total = max_steps
    rows_log: list[dict[str, Any]] = []
    run = {"loss": 0.0, "cos": 0.0, "def": 0.0, "n": 0}
    best = (float("inf"), -1)
    step = 0
    net.train()
    while step < total:
        if step == 300:   # fix the schedule length from the measured speed
            per = (time.time() - t0) / 300.0
            total = int(min(max_steps, max(1000, minutes * 60.0 / per)))
            log.info("fwd train: %.1f ms/step -> %d steps", per * 1000, total)
        for g_ in opt.param_groups:
            g_["lr"] = lr_at(step, total)
        s = data.sample(B, gen)
        x, T, Dt = data.batch(s)
        with torch.autocast("cuda", dtype=torch.float16, enabled=use_amp):
            I, D = net(*x)
        loss, cos, ld = fwd_loss(I.float(), D.float(), T, Dt, cfg.fwd_defect_weight)
        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        scaler.step(opt)
        scaler.update()
        run["loss"] += float(loss.detach())
        run["cos"] += float(cos.detach())
        run["def"] += float(ld.detach())
        run["n"] += 1
        step += 1
        if step % 1000 == 0 or step == total:
            v = validate() if vbatches else {"loss": float("nan"), "cos": float("nan"),
                                             "def": float("nan")}
            row = {"step": step, "minutes": (time.time() - t0) / 60.0,
                   "lr": opt.param_groups[0]["lr"],
                   "train_loss": run["loss"] / run["n"], "train_cos": run["cos"] / run["n"],
                   "train_def": run["def"] / run["n"], "val_loss": v["loss"],
                   "val_cos": v["cos"], "val_def": v["def"]}
            rows_log.append(row)
            log.info("fwd step %d/%d %.1f min train cos %.4f def %.3f | val cos %.4f def %.3f",
                     step, total, row["minutes"], row["train_cos"], row["train_def"],
                     row["val_cos"], row["val_def"])
            run = {"loss": 0.0, "cos": 0.0, "def": 0.0, "n": 0}
            pd.DataFrame(rows_log).to_csv(out / "train_log.csv", index=False)
            if v["loss"] < best[0]:
                best = (v["loss"], step)
    meta = {"steps": step, "minutes": (time.time() - t0) / 60.0, "best_val_loss": best[0],
            "best_step": best[1], "final": rows_log[-1] if rows_log else {},
            "config": {k: v for k, v in cfg.to_dict().items() if k.startswith("fwd_")},
            **dict(info or {})}
    path = export_npz(net, spec, out / "fwd_model.npz", meta)
    (out / "summary.json").write_text(json.dumps(meta, indent=1, default=str))
    return path
