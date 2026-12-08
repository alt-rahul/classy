"""W17: the fixed-shape batch code of scripts/w17_tpu_train.py (pure numpy; no third-party model code runs here)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import w17_tpu_train as W  # noqa: E402


def _graph(rng, n):
    nx = rng.random((n, W.NODE_DIM)).astype(np.float32)
    m = max(0, n - 1 + int(rng.integers(0, 3)))
    src = rng.integers(0, n, m).astype(np.int32)
    dst = rng.integers(0, n, m).astype(np.int32)
    ex = (rng.random((m, W.EDGE_DIM)) > 0.5).astype(np.float32)
    return nx, np.concatenate([src, dst]), np.concatenate([dst, src]), np.concatenate([ex, ex])


def _ref_pack(graphs):
    """The author's layout (pack_graph_batch), in numpy."""
    xs, s, d, e, b, off = [], [], [], [], [], 0
    for gi, g in enumerate(graphs):
        if g is None:
            xs.append(np.zeros((1, W.NODE_DIM), np.float32))
            b.append(np.full(1, gi))
            off += 1
            continue
        nx, es, ed, ex = g
        xs.append(nx)
        b.append(np.full(len(nx), gi))
        s.append(es + off)
        d.append(ed + off)
        e.append(ex)
        off += len(nx)
    return (np.concatenate(xs), np.concatenate(s), np.concatenate(d), np.concatenate(e), np.concatenate(b),
            len(graphs))


def _gnn(node_x, src, dst, ex, b, n_graphs, w):
    """Two message-passing layers, sum and mean readout: the segment structure of the GINE tower."""
    h = node_x @ w["n"]
    ee = ex @ w["e"]
    for _ in range(2):
        agg = np.zeros_like(h)
        np.add.at(agg, dst, np.maximum(h[src] + ee, 0.0))
        h = np.tanh(h + agg)
    pool = np.zeros((n_graphs, h.shape[1]))
    cnt = np.zeros((n_graphs, 1))
    np.add.at(pool, b, h)
    np.add.at(cnt, b, 1.0)
    return pool / np.maximum(cnt, 1.0)


def test_pack_fixed_keeps_real_embeddings():
    rng = np.random.default_rng(0)
    graphs = [_graph(rng, int(rng.integers(1, 30))) for _ in range(40)]
    graphs[7] = None
    w = {"n": rng.normal(size=(W.NODE_DIM, 8)) * 0.3, "e": rng.normal(size=(W.EDGE_DIM, 8)) * 0.3}
    ref = _gnn(*_ref_pack(graphs), w)
    gb = W.pack_fixed(graphs, 48, 2048, 4096)
    out = _gnn(gb["node_x"], gb["e_src"], gb["e_dst"], gb["e_x"].astype(np.float32), gb["b_idx"], 48, w)
    assert np.allclose(out[:40], ref, atol=1e-12)
    assert gb["node_x"].shape == (2048, W.NODE_DIM) and gb["e_x"].dtype == np.uint8
    assert (gb["b_idx"][gb["n_nodes"]:] == 47).all()
    assert (gb["e_src"][gb["n_edges"]:] == gb["n_nodes"]).all()
    with pytest.raises(ValueError):
        W.pack_fixed(graphs, 40, 2048, 4096)          # no pad slot left


def test_build_batch_mask_and_truncation():
    rng = np.random.default_rng(1)
    graphs = [_graph(rng, 10) for _ in range(50)]
    sizes = W.graph_sizes(graphs)
    fp = rng.integers(0, 3, (50, 16)).astype(np.uint8)
    meta = rng.random((20, 4)).astype(np.float32)
    adduct = np.arange(20) % 17
    b_rows = np.array([0, 1, 2, 3])
    pos = np.array([5, 6, 5, 7])                      # positive 0 and 2: the same molecule
    hard = list(range(10, 40))
    x = rng.random((4, 61, 2)).astype(np.float32)
    n_pad = 10 * 20 + 1                               # room for 20 molecules of 10 nodes, plus the pad node
    b, st = W.build_batch(b_rows, pos, hard, x, meta, adduct, fp, graphs, sizes, (64, n_pad, 4096))
    assert st["mols"] == 20 and st["dropped"] == 14
    m = b["mask"]
    assert m.shape == (4, 64) and m[:, 20:].all()
    assert m[0, 2] and m[2, 0] and not m[0, 0] and not m[2, 2] and not m[1, 3]
    assert (b["ft"][:20] == fp[np.concatenate([pos, hard])[:20]]).all() and not b["ft"][20:].any()


def test_choose_pads():
    cfg = {"batch_size": 128, "hard_queries": 96, "hard_negatives": 16}
    m, n, e = W.choose_pads([(1500, 40000, 85000), (1600, 47000, 99000)], cfg)
    assert m == 1728 and m > 1664 and n % 2048 == 0 and n > 47000 * 1.1 and e % 2048 == 0 and e >= 99000 * 1.1


def test_notebooks_build():
    import make_w17_tpu as mw
    src = Path(__file__).resolve().parents[1] / "data" / "external" / "kaggle_notebooks"
    if not (src / "hukumjailer__casmi26-dreams-gine-fold1.ipynb").is_file():
        pytest.skip("author notebook not pulled")
    for job in mw.JOBS:
        rep = mw.validate(job)
        assert rep["cells"][1] == "w17-env" and "w17-train" in rep["cells"]
        body = mw.body(job, "OWNER")
        assert body["isPrivate"] and not body["enableGpu"]
        assert body["enableTpu"] == (mw.JOBS[job]["accel"] == "tpu")
        assert body.get("machineShape") == ("Tpu1VmV38" if mw.JOBS[job]["accel"] == "tpu" else None)
        assert json.loads(body["text"])["cells"]
