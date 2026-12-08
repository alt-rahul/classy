"""W17: fixed-shape re-run of the author's DreaMS-GINE stage-B trainer on PyTorch/XLA (Kaggle TPU) or on CPU.

Runs only inside our private Kaggle kernels: scripts/make_w17_tpu.py writes this file to /kaggle/working and runs it
after the author's source cell and prepare step. It imports the author's modules from /kaggle/working
(train_dreams_gine: CFG, augment_spec_batch, evaluate_val_mrr, export_fp16_fourier_fp32, build_mol_graph_cache;
dreams_gine_model; gine_encoder; dreams_backbone) and keeps the author's recipe: the same CFG, the same sampler (same
numpy RNG stream), loss, optimizer groups, cosine schedule, freeze of the spectrum tower in epochs 1-2, SWA from
epoch 12 and the same export.

What changes, and why (XLA compiles one graph per input shape and stalls on every device-to-host read):
1. Fixed shapes. A micro-batch's molecules (128 positives + up to 96 x 16 hard negatives) are padded to M_PAD slots,
   its graph nodes / edges to N_PAD / E_PAD. Pad nodes and pad edges belong to the last (pad) slot only, so the real
   molecule embeddings are unchanged; pad molecules are masked out of the logits with -1e4, as the author masks
   duplicate positives. A micro-batch that would overflow N_PAD / E_PAD drops its last hard negatives (counted).
2. No host sync inside a step: the loss is summed on the device; encode_spectra skips the adduct range check (a
   tensor -> bool read; the prepare step only writes ids 0-16, so the clamp never fires).
3. The Fourier phase is computed in exact fp32: x @ b with an inner dimension of 1 equals the broadcast product
   x * b. On TPU the matmul would run with bf16 inputs, and m/z phases of up to about 1e4 rad would lose all meaning.
4. No fp16 autocast or GradScaler (fp32 parameters; the TPU runs matmuls as bf16 passes with fp32 accumulation), no
   gradient checkpointing.
5. The epoch monitor (the author's evaluate_val_mrr, verbatim) runs on a CPU copy of the weights.
Full train (--val-fold -1) follows W12's FULL_PATCH: an in-sample NP monitor of 2,000 spectra (seed + 7) and final
weights = the SWA average of epochs 12-16.

Modes: ``probe`` (checks, epoch-0 monitor, timed steps of the frozen and the unfrozen phase, w17_probe.json) and
``train`` (the full 16-epoch run and export, w17_train.json).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import queue
import random
import sys
import threading
import time
from pathlib import Path

import numpy as np

WORK = Path("/kaggle/working")
NODE_DIM, EDGE_DIM = 24, 7          # gine_encoder.NODE_DIM / EDGE_DIM (asserted against the module in main)


def say(*a) -> None:
    print("[w17]", *a, flush=True)


def pad_up(x: float, m: int) -> int:
    return int(-(-int(math.ceil(x)) // m) * m)


# --- fixed-shape batch building (pure numpy; tests/test_w17_tpu.py) --------------------------------------------------

def graph_sizes(graphs) -> tuple[np.ndarray, np.ndarray]:
    """Nodes and edges per molecule as the author's pack_graph_batch lays them out (None -> one empty node)."""
    nn_ = np.array([1 if g is None else len(g[0]) for g in graphs], dtype=np.int64)
    ne_ = np.array([0 if g is None else len(g[1]) for g in graphs], dtype=np.int64)
    return nn_, ne_


def pack_fixed(graphs, m_pad: int, n_pad: int, e_pad: int) -> dict:
    """The author's pack_graph_batch padded to fixed shapes. Real graph i -> slot i (a None graph -> one zero node, as
    the author does); pad nodes -> slot m_pad - 1; pad edges -> self loops on the first pad node. Needs
    len(graphs) <= m_pad - 1, real nodes < n_pad and real edges <= e_pad."""
    if len(graphs) > m_pad - 1:
        raise ValueError(f"{len(graphs)} graphs for {m_pad} slots")
    node_x = np.zeros((n_pad, NODE_DIM), np.float32)
    b_idx = np.full(n_pad, m_pad - 1, np.int64)
    e_src = np.zeros(e_pad, np.int64)
    e_dst = np.zeros(e_pad, np.int64)
    e_x = np.zeros((e_pad, EDGE_DIM), np.uint8)
    off = eo = 0
    for gi, g in enumerate(graphs):
        if g is None:
            if off >= n_pad:
                raise ValueError("node overflow")
            b_idx[off] = gi
            off += 1
            continue
        nx, es, ed, ex = g
        n, k = len(nx), len(es)
        if off + n >= n_pad or eo + k > e_pad:
            raise ValueError("node or edge overflow")
        node_x[off:off + n] = nx
        b_idx[off:off + n] = gi
        if k:
            e_src[eo:eo + k] = es
            e_src[eo:eo + k] += off
            e_dst[eo:eo + k] = ed
            e_dst[eo:eo + k] += off
            e_x[eo:eo + k] = ex
            eo += k
        off += n
    e_src[eo:] = off
    e_dst[eo:] = off
    return {"node_x": node_x, "e_src": e_src, "e_dst": e_dst, "e_x": e_x, "b_idx": b_idx,
            "n_nodes": off, "n_edges": eo}


class Sampler:
    """The author's micro-batch sampler, line for line (same numpy RNG stream): 40% NP rows + 60% fit rows with
    replacement, then up to hard_negatives same-formula hard negatives for the first hard_queries positives, then
    the author's spectrum augmentation (``augment`` = train_dreams_gine.augment_spec_batch)."""

    def __init__(self, cfg: dict, rng, fit_rows, fit_np_rows, mol_idx_arr, formulas_arr, formula_to_fit: dict,
                 spec_x, spec_meta, augment):
        self.cfg, self.rng = cfg, rng
        self.fit_rows, self.fit_np_rows = fit_rows, fit_np_rows
        self.mol_idx_arr, self.formulas_arr = mol_idx_arr, formulas_arr
        # numpy arrays instead of lists: rng.choice draws the same numbers from either
        self.pool = {f: np.asarray(v, dtype=np.int64) for f, v in formula_to_fit.items()}
        self.spec_x, self.spec_meta, self.augment = spec_x, spec_meta, augment

    def sample(self):
        c, rng = self.cfg, self.rng
        bs = int(c["batch_size"])
        n_np = int(bs * 0.40)
        b_rows = np.concatenate([rng.choice(self.fit_np_rows, size=n_np, replace=True),
                                 rng.choice(self.fit_rows, size=bs - n_np, replace=True)])
        pos_mols = self.mol_idx_arr[b_rows]
        hard_mols = []
        seen_m = set(int(x) for x in pos_mols)
        hn = int(c["hard_negatives"])
        for qi in range(min(int(c["hard_queries"]), len(pos_mols))):
            pool = self.pool.get(str(self.formulas_arr[int(pos_mols[qi])]))
            if pool is not None and len(pool) > 1:
                cnt = 0
                for cand in rng.choice(pool, size=min(len(pool), hn + 2), replace=False):
                    ci = int(cand)
                    if ci not in seen_m:
                        seen_m.add(ci)
                        hard_mols.append(ci)
                        cnt += 1
                        if cnt >= hn:
                            break
        x_aug = self.augment(self.spec_x[b_rows], self.spec_meta[b_rows], rng, c["mz_jitter_da"], c["int_jitter"],
                             c["peak_drop_p"])
        return b_rows, pos_mols, hard_mols, x_aug


def build_batch(b_rows, pos_mols, hard_mols, x_aug, spec_meta, adduct, fp, graphs, sizes, pads) -> tuple[dict, dict]:
    """Fixed-shape arrays of one micro-batch. mask[i, j] True = logit -1e4 (an accidental duplicate of positive i, or
    a pad slot), exactly the author's same_m mask on the real columns."""
    m_pad, n_pad, e_pad = pads
    nn_, ne_ = sizes
    pos = np.asarray(pos_mols, dtype=np.int64)
    all_m = np.concatenate([pos, np.asarray(hard_mols, dtype=np.int64)])
    cn, ce = np.cumsum(nn_[all_m]), np.cumsum(ne_[all_m])
    fits = (cn < n_pad) & (ce <= e_pad) & (np.arange(1, len(all_m) + 1) <= m_pad - 1)
    k = len(all_m) if fits.all() else int(np.argmin(fits))
    if k < len(pos):
        raise ValueError("the positives alone overflow the pads")
    all_m = all_m[:k]
    gb = pack_fixed([graphs[int(m)] for m in all_m], m_pad, n_pad, e_pad)
    ft = np.zeros((m_pad, fp.shape[1]), np.uint8)
    ft[:k] = fp[all_m]
    bs = len(pos)
    mask = np.ones((bs, m_pad), dtype=bool)
    same = pos[:, None] == all_m[None, :]
    same[np.arange(bs), np.arange(bs)] = False
    mask[:, :k] = same
    out = {"x": np.ascontiguousarray(x_aug, dtype=np.float32), "meta": np.asarray(spec_meta[b_rows], np.float32),
           "ad": np.asarray(adduct[b_rows], np.int64), "ft": ft, "mask": mask,
           **{k_: gb[k_] for k_ in ("node_x", "e_src", "e_dst", "e_x", "b_idx")}}
    return out, {"mols": int(k), "nodes": int(gb["n_nodes"]), "edges": int(gb["n_edges"]),
                 "dropped": int(len(pos) + len(hard_mols) - k)}


def choose_pads(sim_sizes: list[tuple[int, int, int]], cfg: dict, margin: float = 1.10) -> tuple[int, int, int]:
    """M_PAD = the largest possible molecule count + 1 pad slot, rounded to 64; N_PAD / E_PAD = margin x the largest
    simulated node / edge count, rounded up to 2,048."""
    m_max = int(cfg["batch_size"]) + int(cfg["hard_queries"]) * int(cfg["hard_negatives"])
    n_max = max(s[1] for s in sim_sizes)
    e_max = max(s[2] for s in sim_sizes)
    return pad_up(m_max + 1, 64), pad_up(n_max * margin + 1, 2048), pad_up(e_max * margin, 2048)


# --- kernel-side run ---------------------------------------------------------------------------------------------

def parse(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=("probe", "train"), required=True)
    p.add_argument("--device", choices=("xla", "cpu"), required=True)
    p.add_argument("--out", required=True, help="output directory (the prepare step's out_dir)")
    p.add_argument("--version", required=True)
    p.add_argument("--val-fold", type=int, required=True)
    p.add_argument("--seed", type=int, default=None, help="default: the author's CFG seed")
    p.add_argument("--deadline", type=float, default=0.0, help="unix time: stop training, then export / report")
    p.add_argument("--workers", type=int, default=max(1, min(32, (os.cpu_count() or 4) - 2)))
    p.add_argument("--probe-frozen-steps", type=int, default=60)
    p.add_argument("--probe-steps", type=int, default=100)
    p.add_argument("--probe-eval", type=int, default=600, help="queries of the epoch-0 monitor (0 = skip)")
    p.add_argument("--precision", default="default", help="XLA matmul precision: default / high / highest")
    p.add_argument("--checks", action="store_true", help="equivalence checks (pack, patches, XLA vs CPU loss)")
    return p.parse_args(argv)


def main(argv=None) -> int:
    a = parse(argv)
    t0 = time.time()
    deadline = a.deadline or (t0 + 1e9)
    if a.device == "xla":
        os.environ.setdefault("PJRT_DEVICE", "TPU")
    sys.path.insert(0, str(WORK))
    import pandas as pd
    import torch
    import torch.nn.functional as F
    import dreams_backbone as DB
    import gine_encoder as GE
    import train_dreams_gine as T
    from dreams_gine_model import DreaMSGINEDualEncoder
    assert (GE.NODE_DIM, GE.EDGE_DIM) == (NODE_DIM, EDGE_DIM)

    cfg = dict(T.CFG)
    cfg.update({"version": a.version, "val_identity_fold": int(a.val_fold), "output": str(Path(a.out))})
    if a.seed is not None:
        cfg["seed"] = int(a.seed)
    rep: dict = {"mode": a.mode, "device": a.device, "cfg_changed": {k: cfg[k] for k in ("version", "val_identity_fold",
                                                                                        "output", "seed")},
                 "torch": torch.__version__, "cpu_count": os.cpu_count()}

    # --- patches (see the module docstring, 2 and 3); the originals are kept for the equivalence check
    orig_ff, orig_es = DB.FourierFeatures.forward, DB.DreaMSDualEncoderV1.encode_spectra

    def ff_exact(self, x):
        orig_dtype = x.dtype
        assert x.shape[-1] == 1 and self.b.shape[0] == 1
        phase = (2.0 * math.pi) * (x.float() * self.b.float())
        if self.funcs == "both":
            out = torch.cat((torch.cos(phase), torch.sin(phase)), dim=-1)
        elif self.funcs == "cos":
            out = torch.cos(phase)
        else:
            out = torch.sin(phase)
        return out.to(orig_dtype)

    def es_nosync(self, spec, meta, adduct):
        embs = self.backbone(spec)
        h_prec = embs[:, 0, :]
        frag_valid = (spec[:, 1:, 0] > 0).to(embs.dtype).unsqueeze(-1)
        denom = frag_valid.sum(dim=1).clamp(min=1.0)
        h_frag = (embs[:, 1:, :] * frag_valid).sum(dim=1) / denom
        h = self.spec_norm(h_prec + self.pool_fuse(torch.cat([h_prec, h_frag], dim=-1)) + self.meta_enc(meta)
                           + self.adduct_emb(adduct))
        return F.normalize(self.spec_projection(h), dim=-1), self.fp_head(h)

    DB.FourierFeatures.forward = ff_exact
    DB.DreaMSDualEncoderV1.encode_spectra = es_nosync

    torch.manual_seed(cfg["seed"])
    np.random.seed(cfg["seed"])
    random.seed(cfg["seed"])
    work, out = Path(cfg["work"]), Path(cfg["output"])
    out.mkdir(parents=True, exist_ok=True)
    ip = json.loads((out / "input_paths.json").read_text())
    v2_ckpt_p = Path(ip["paths"]["dreams_v2_ckpt"])
    cfg["ssl_args"] = json.loads((v2_ckpt_p.parent / "config.json").read_text())["ssl_args"]

    shapes = np.load(work / "meta_shapes.npy")
    n_mols, fp_bits, n_spec, seq_len, n_ch = map(int, shapes)
    assert fp_bits == int(cfg["fp_bits"])
    mol_df = pd.read_parquet(work / "molecules.parquet")
    spec_df = pd.read_parquet(work / "spectra.parquet")
    fp = np.memmap(work / "mol_fp.u8", dtype=np.uint8, mode="r", shape=(n_mols, fp_bits))
    spec_x = np.memmap(work / "spec_x.f32", dtype=np.float32, mode="r", shape=(len(spec_df), seq_len, n_ch))
    spec_meta = np.memmap(work / "spec_meta.f32", dtype=np.float32, mode="r", shape=(len(spec_df), 4))
    adduct = spec_df["adduct"].values.astype(np.int64)
    assert int(adduct.max()) < int(cfg["n_adducts"]) and int(adduct.min()) >= 0
    t_g = time.time()
    mol_graphs = T.build_mol_graph_cache(mol_df["smiles"].astype(str).tolist(), max_workers=a.workers)
    rep["graph_cache_s"] = round(time.time() - t_g, 1)
    sizes = graph_sizes(mol_graphs)

    val_fold = int(cfg["val_identity_fold"])
    fit_rows = np.where(spec_df["fold"].values != val_fold)[0]
    fit_np_rows = np.where((spec_df["fold"].values != val_fold) & (spec_df["is_np"].values))[0]
    val_rows = np.where((spec_df["fold"].values == val_fold) & (spec_df["is_np"].values))[0]
    if val_fold < 0:   # W12 FULL_PATCH: in-sample NP monitor, decides nothing
        val_rows = np.sort(np.random.default_rng(int(cfg["seed"]) + 7).choice(
            np.where(spec_df["is_np"].values)[0], size=2000, replace=False))
    assert len(val_rows) >= 1000, len(val_rows)
    formula_to_fit = collections.defaultdict(list)
    formula_to_all = collections.defaultdict(list)
    mass_bins_all = collections.defaultdict(list)
    for mi, r in enumerate(mol_df.itertuples(index=False)):
        f = str(r.formula)
        formula_to_all[f].append(mi)
        mass_bins_all[int(round(float(r.exact_mass) * 100.0))].append(mi)
        if int(r.fold) != val_fold:
            formula_to_fit[f].append(mi)
    mol_idx_arr = spec_df["mol_idx"].values
    formulas_arr = mol_df["formula"].values

    # pads from a simulated stream (its own RNG: the training stream is untouched)
    sim = Sampler(cfg, np.random.default_rng(int(cfg["seed"]) + 4242), fit_rows, fit_np_rows, mol_idx_arr,
                  formulas_arr, formula_to_fit, spec_x, spec_meta, lambda x, *r: x)
    sim_sizes = []
    for _ in range(300):
        _, pm, hm, _ = sim.sample()
        am = np.concatenate([np.asarray(pm, np.int64), np.asarray(hm, np.int64)])
        sim_sizes.append((len(am), int(sizes[0][am].sum()), int(sizes[1][am].sum())))
    pads = choose_pads(sim_sizes, cfg)
    sm = np.array(sim_sizes)
    rep["pads"] = {"m_pad": pads[0], "n_pad": pads[1], "e_pad": pads[2],
                   "sim_mean": [round(float(v), 1) for v in sm.mean(0)], "sim_max": [int(v) for v in sm.max(0)]}
    say("pads", json.dumps(rep["pads"]))

    # --- model: as the author (CPU init under the seed, v3 weights into .base), plus a CPU twin for the monitor
    model_cpu = DreaMSGINEDualEncoder(cfg)
    v2_ck = torch.load(v2_ckpt_p, map_location="cpu", weights_only=True)
    v2_sd = v2_ck["state_dict"] if isinstance(v2_ck, dict) and "state_dict" in v2_ck else v2_ck
    model_cpu.base.load_state_dict({k: (v.float() if v.is_floating_point() else v) for k, v in v2_sd.items()},
                                   strict=True)
    del v2_ck, v2_sd
    n_par = sum(p.numel() for p in model_cpu.parameters())
    say(f"model {n_par:,} params (author: 111,712,881)")
    rep["params"] = n_par

    def put(model_to, sd):
        model_to.load_state_dict({k: v.detach().cpu() for k, v in sd.items()}, strict=True)

    if a.device == "xla":
        import torch_xla
        import torch_xla.core.xla_model as xm
        import torch_xla.debug.metrics as met
        dev = torch_xla.device() if hasattr(torch_xla, "device") else xm.xla_device()
        sync = getattr(torch_xla, "sync", None) or xm.mark_step
        try:
            import torch_xla.runtime as xr
            rep["xla"] = {"version": getattr(torch_xla, "__version__", "?"), "device_type": xr.device_type(),
                          "devices": xr.global_runtime_device_count()}
        except Exception as exc:  # noqa: BLE001
            rep["xla"] = {"version": getattr(torch_xla, "__version__", "?"), "err": str(exc)[:200]}
        if a.precision != "default":
            try:
                torch_xla._XLAC._xla_set_mat_mul_precision(a.precision)
            except Exception as exc:  # noqa: BLE001
                rep["xla"]["precision_err"] = str(exc)[:200]
        rep["xla"]["precision"] = a.precision

        def compiles():
            d = met.metric_data("CompileTime")
            return (int(d[0]), round(float(d[1]) / 1e9, 1)) if d else (0, 0.0)

        def wait_dev():
            xm.wait_device_ops()

        def mem():
            try:
                return {k: v for k, v in dict(xm.get_memory_info(dev)).items()}
            except Exception as exc:  # noqa: BLE001
                return str(exc)[:200]
    else:
        dev = torch.device("cpu")

        def sync():
            return None

        def compiles():
            return (0, 0.0)

        def wait_dev():
            return None

        def mem():
            return None
    say("device", dev, json.dumps(rep.get("xla", {})))

    import copy
    model = copy.deepcopy(model_cpu).to(dev) if a.device == "xla" else model_cpu
    m_pad = pads[0]
    tgt = torch.arange(int(cfg["batch_size"]), device=dev, dtype=torch.long)

    def to_dev(b):
        return {k: torch.from_numpy(v).to(dev) for k, v in b.items()}

    def loss_fn(net, t):
        zs, fp_logits = net.encode_spectra(t["x"], t["meta"], t["ad"])
        ft = t["ft"].float()
        gb = (t["node_x"], t["e_src"], t["e_dst"], t["e_x"].float(), t["b_idx"], m_pad)
        zm = net.encode_molecules(ft, graph_batch=gb)
        logits = (zs.float() @ zm.float().T) / float(cfg["temperature"])
        logits = logits.masked_fill(t["mask"], -1e4)
        l_nce = F.cross_entropy(logits, tgt if t["x"].device == tgt.device else tgt.cpu())
        l_aux = F.binary_cross_entropy_with_logits(fp_logits.float(), (ft[:int(cfg["batch_size"])] > 0).float())
        return l_nce + float(cfg["aux_weight"]) * l_aux, l_nce, l_aux

    def monitor(net_dev, max_q):
        t_e = time.time()
        if a.device == "xla":
            put(model_cpu, net_dev.state_dict())
        vm = T.evaluate_val_mrr(model_cpu, spec_x, spec_meta, adduct, fp, mol_graphs, spec_df, mol_df, val_rows,
                                formula_to_all, mass_bins_all, torch.device("cpu"), cfg, max_queries=max_q)
        vm["eval_s"] = round(time.time() - t_e, 1)
        return vm

    # --- equivalence checks (CPU, cheap; XLA vs CPU loss with --checks)
    rng_c = np.random.default_rng(1)
    if a.checks:
        model_cpu.eval()
        with torch.no_grad():
            ids = rng_c.choice(n_mols, size=64, replace=False)
            ft = torch.as_tensor(fp[ids], dtype=torch.float32)
            z_ref = model_cpu.encode_molecules(ft, graph_batch=GE.pack_graph_batch([mol_graphs[i] for i in ids],
                                                                                     torch.device("cpu")))
            gb = pack_fixed([mol_graphs[i] for i in ids], 72, 64 * 96 + 1, 64 * 260)
            ftp = torch.zeros((72, fp_bits))
            ftp[:64] = ft
            z_pad = model_cpu.encode_molecules(ftp, graph_batch=(
                torch.from_numpy(gb["node_x"]), torch.from_numpy(gb["e_src"]), torch.from_numpy(gb["e_dst"]),
                torch.from_numpy(gb["e_x"]).float(), torch.from_numpy(gb["b_idx"]), 72))[:64]
            rows = rng_c.choice(len(spec_df), size=32, replace=False)
            xs = torch.as_tensor(spec_x[rows])
            ms = torch.as_tensor(spec_meta[rows])
            ad = torch.as_tensor(adduct[rows])
            fe = model_cpu.base.backbone.fourier_enc
            ph = xs[..., [0]]
            ff_d = float((orig_ff(fe, ph) - ff_exact(fe, ph)).abs().max())
            DB.FourierFeatures.forward = orig_ff
            zs0, pl0 = orig_es(model_cpu.base, xs, ms, ad)
            DB.FourierFeatures.forward = ff_exact
            zs1, pl1 = es_nosync(model_cpu.base, xs, ms, ad)
        rep["check_cpu"] = {"pack_max_abs": float((z_ref - z_pad).abs().max()), "fourier_max_abs": ff_d,
                            "encode_spectra_max_abs": max(float((zs0 - zs1).abs().max()),
                                                          float((pl0 - pl1).abs().max()))}
        say("check_cpu", json.dumps(rep["check_cpu"]))

    # --- epoch 0 monitor (the author: 0.62448 val_comb_mrr25 on fold 1, 600 queries, T4 fp16)
    vm0 = None
    if a.mode == "train" or a.probe_eval:
        vm0 = monitor(model, 600 if a.mode == "train" else a.probe_eval)
        say("EPOCH 0:", json.dumps(vm0))
        rep["epoch0"] = vm0

    # --- training stream (the author's RNG order) and producer thread
    rng = np.random.default_rng(cfg["seed"])
    sampler = Sampler(cfg, rng, fit_rows, fit_np_rows, mol_idx_arr, formulas_arr, formula_to_fit, spec_x, spec_meta,
                      T.augment_spec_batch)
    q: queue.Queue = queue.Queue(maxsize=8)
    stop = threading.Event()
    prod_s = []

    def producer():
        while not stop.is_set():
            t_p = time.time()
            item = build_batch(*sampler.sample(), spec_meta, adduct, fp, mol_graphs, sizes, pads)
            prod_s.append(time.time() - t_p)
            while not stop.is_set():
                try:
                    q.put(item, timeout=1.0)
                    break
                except queue.Full:
                    continue

    if a.checks:   # XLA vs CPU loss and gradient norm on one real batch, dropout off (its own RNG stream)
        s2 = Sampler(cfg, np.random.default_rng(99), fit_rows, fit_np_rows, mol_idx_arr, formulas_arr, formula_to_fit,
                     spec_x, spec_meta, T.augment_spec_batch)
        b, _ = build_batch(*s2.sample(), spec_meta, adduct, fp, mol_graphs, sizes, pads)
        res = {}
        for name, net, d in (("cpu", model_cpu, torch.device("cpu")), (a.device, model, dev)):
            net.eval()
            net.zero_grad(set_to_none=True)
            t_c = time.time()
            tb = {k: torch.from_numpy(v).to(d) for k, v in b.items()}
            lo, ln, la = loss_fn(net, tb)
            lo.backward()
            gn = torch.sqrt(sum((p.grad.float() ** 2).sum() for p in net.parameters() if p.grad is not None))
            sync()
            res[name] = {"loss": float(lo.detach().cpu()), "nce": float(ln.detach().cpu()),
                         "aux": float(la.detach().cpu()), "grad_norm": float(gn.cpu()), "s": round(time.time() - t_c, 1)}
            net.zero_grad(set_to_none=True)
            if name == a.device:
                break
        if a.device != "cpu":
            res["rel_loss"] = abs(res[a.device]["loss"] - res["cpu"]["loss"]) / abs(res["cpu"]["loss"])
            res["rel_grad"] = abs(res[a.device]["grad_norm"] - res["cpu"]["grad_norm"]) / res["cpu"]["grad_norm"]
        res["compiles"] = compiles()
        rep["check_loss"] = res
        say("check_loss", json.dumps(res))

    # --- optimizer as the author
    bb_params, head_params, gine_wd, gine_nowd = [], [], [], []
    for n, p in model.named_parameters():
        if n == "gine_gate" or (n.startswith("gine") and (p.ndim < 2 or "norm" in n or "bias" in n)):
            gine_nowd.append(p)
        elif n.startswith("gine"):
            gine_wd.append(p)
        elif n.startswith("base.backbone"):
            bb_params.append(p)
        else:
            head_params.append(p)
    opt = torch.optim.AdamW([
        {"params": gine_wd, "lr": cfg["lr_gine"], "weight_decay": cfg["weight_decay"]},
        {"params": gine_nowd, "lr": cfg["lr_gine"], "weight_decay": 0.0},
        {"params": head_params, "lr": cfg["lr_head"], "weight_decay": cfg["weight_decay"]},
        {"params": bb_params, "lr": cfg["lr_backbone"], "weight_decay": cfg["weight_decay"]},
    ])
    total_steps = cfg["epochs"] * cfg["steps_per_epoch"]
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=total_steps, eta_min=2e-6)
    ga_n = int(cfg["grad_accum"])
    stats = collections.Counter()

    def run_steps(n_steps, spec_req, log_every=0, tag=""):
        """n_steps optimizer steps (grad_accum micro-batches each); returns (mean loss, s per step after the first
        5 steps, steps done, s for the first 5 steps, per-step losses)."""
        for p in bb_params + head_params:
            p.requires_grad = spec_req
        model.train()
        opt.zero_grad(set_to_none=True)
        l_sum = torch.zeros((), device=dev)
        n_mb = 0
        t_s = time.time()
        t_warm = None
        losses = []
        done = 0
        for step in range(n_steps):
            if time.time() > deadline:
                break
            l_step = torch.zeros((), device=dev)
            for _ in range(ga_n):
                bt, st = q.get()
                for k_, v_ in st.items():
                    stats[k_] += v_
                stats["mb"] += 1
                stats["dropped_mb"] += int(st["dropped"] > 0)
                t = to_dev(bt)
                loss, _, _ = loss_fn(model, t)
                (loss / ga_n).backward()
                l_step = l_step + loss.detach()
                n_mb += 1
                sync()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            opt.zero_grad(set_to_none=True)
            sched.step()
            l_sum = l_sum + l_step
            sync()
            losses.append(l_step)
            done += 1
            if done == 5:
                wait_dev()
                t_warm = time.time()
                say(f"{tag} warm-up 5 steps {t_warm - t_s:.1f} s, compiles {compiles()}, mem {mem()}")
            if log_every and done % log_every == 0:
                say(f"{tag} step {done} loss {float(l_step.detach().cpu()) / ga_n:.4f} "
                    f"{(time.time() - (t_warm or t_s)) / max(1, done - (5 if t_warm else 0)):.3f} s/step")
        wait_dev()
        t_end = time.time()
        per = (t_end - t_warm) / (done - 5) if t_warm and done > 5 else (t_end - t_s) / max(1, done)
        ls = [float(v.cpu()) / ga_n for v in losses]
        return (float(l_sum.cpu()) / max(1, n_mb)), per, done, (round(t_warm - t_s, 1) if t_warm else None), ls

    th = threading.Thread(target=producer, daemon=True)
    th.start()

    if a.mode == "probe":
        ph = {}
        for tag, n_st, req in (("frozen", a.probe_frozen_steps, False), ("unfrozen", a.probe_steps, True)):
            c0 = compiles()
            ml, per, done, warm, ls = run_steps(n_st, req, log_every=20, tag=tag)
            ph[tag] = {"steps": done, "mean_loss": round(ml, 4), "s_per_step": round(per, 3),
                       "s_per_microbatch": round(per / ga_n, 3), "warmup_5_steps_s": warm,
                       "compiles_before_after": [c0, compiles()], "loss_first_last10": [
                           round(float(np.mean(ls[:10])), 4) if ls else None,
                           round(float(np.mean(ls[-10:])), 4) if ls else None], "mem": mem()}
            say(tag, json.dumps(ph[tag]))
        rep["phases"] = ph
        rep["t4_reference"] = {"s_per_microbatch_frozen": round(184.2 / 800, 3),
                               "s_per_microbatch_unfrozen": round((570.0 - 20.0) / 800, 3),
                               "epoch1_mean_loss": 1.3308, "epoch0_val_comb_mrr25": 0.62448,
                               "note": "author's fold-1 log: ep_s 184 (frozen) / 570 (unfrozen, incl. a 600-query "
                                       "monitor, about 20 s assumed)"}
        stop.set()
        rep["producer_s_per_microbatch"] = round(float(np.median(prod_s)), 4) if prod_s else None
        rep["batch_stats"] = {k: (round(v / max(1, stats["mb"]), 1) if k in ("mols", "nodes", "edges") else v)
                              for k, v in stats.items()}
        rep["elapsed_s"] = round(time.time() - t0, 1)
        (WORK / "w17_probe.json").write_text(json.dumps(rep, indent=1, default=str))
        say("PROBE", json.dumps(rep, default=str))
        return 0

    # --- full training (the author's loop with W12's full-train rules when val_fold < 0)
    best_mrr = vm0["val_comb_mrr25"]
    best_sd = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    swa_sd, swa_n = None, 0
    history = [{"epoch": 0, **vm0}]
    for ep in range(1, cfg["epochs"] + 1):
        if time.time() - t0 > cfg["hard_time_limit_s"] or time.time() > deadline:
            break
        t_ep = time.time()
        ml, per, done, _, _ = run_steps(cfg["steps_per_epoch"], ep > cfg["freeze_spec_epochs"])
        vm = monitor(model, 600)
        row = {"epoch": ep, "loss": round(ml, 4), **vm, "ep_s": round(time.time() - t_ep, 1),
               "s_per_step": round(per, 3), "steps": done, "compiles": compiles()}
        history.append(row)
        say(f"EP {ep:02d}: {row}")
        if vm["val_comb_mrr25"] > best_mrr:
            best_mrr = vm["val_comb_mrr25"]
            best_sd = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        if ep >= cfg["swa_start_epoch"]:
            cur = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            if swa_sd is None:
                swa_sd = cur
            else:
                for k in swa_sd:
                    if swa_sd[k].is_floating_point():
                        swa_sd[k] = (swa_sd[k] * swa_n + cur[k]) / (swa_n + 1)
            swa_n += 1
        if done < cfg["steps_per_epoch"]:
            break
    stop.set()
    put(model_cpu, best_sd)
    full_best = T.evaluate_val_mrr(model_cpu, spec_x, spec_meta, adduct, fp, mol_graphs, spec_df, mol_df, val_rows,
                                   formula_to_all, mass_bins_all, torch.device("cpu"), cfg, max_queries=2000)
    full_swa, winner, final_sd = None, "best", best_sd
    if swa_sd is not None and swa_n >= 2:
        put(model_cpu, swa_sd)
        full_swa = T.evaluate_val_mrr(model_cpu, spec_x, spec_meta, adduct, fp, mol_graphs, spec_df, mol_df, val_rows,
                                      formula_to_all, mass_bins_all, torch.device("cpu"), cfg, max_queries=2000)
        if val_fold < 0 or full_swa["val_comb_mrr25"] >= full_best["val_comb_mrr25"]:
            winner, final_sd = "swa", swa_sd
    say(f"FULL 2000-QUERY VAL | BEST={full_best} | SWA={full_swa} | WINNER={winner}")
    export_sd = T.export_fp16_fourier_fp32(final_sd)
    torch.save({"state_dict": export_sd, "cfg": cfg}, out / "final_model.pt")
    (out / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    (out / "config_used.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    import shutil
    for fn in ("dreams_backbone.py", "gine_encoder.py", "dreams_gine_model.py"):
        shutil.copy2(WORK / fn, out / fn)
    rep.update({"swa_n": swa_n, "winner": winner, "batch_stats": dict(stats),
                "producer_s_per_microbatch": round(float(np.median(prod_s)), 4) if prod_s else None,
                "runtime_s": round(time.time() - t0, 1)})
    (out / "training_result.json").write_text(json.dumps({
        "cfg": cfg, "epoch0": vm0, "full_val_2000_best": full_best, "full_val_2000_swa": full_swa, "winner": winner,
        "history": history, "runtime_s": rep["runtime_s"], "w17": rep}, indent=2, default=str), encoding="utf-8")
    # reload check, as the author's train cell (original forward restored)
    DB.FourierFeatures.forward, DB.DreaMSDualEncoderV1.encode_spectra = orig_ff, orig_es
    net = DreaMSGINEDualEncoder(json.loads((out / "config.json").read_text()))
    ck = torch.load(out / "final_model.pt", map_location="cpu", weights_only=True)
    net.load_state_dict({k: (v.float() if v.is_floating_point() else v) for k, v in ck["state_dict"].items()},
                        strict=True)
    say("EXPORT RELOAD VERIFIED OK", round((out / "final_model.pt").stat().st_size / 1e6, 2), "MB, winner", winner)
    (WORK / "w17_train.json").write_text(json.dumps(rep, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
