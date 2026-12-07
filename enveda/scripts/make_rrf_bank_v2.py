"""Thin wrapper over scripts/make_rrf_bank.py (read, not edited): the same bank notebook and kernel for any bank
dataset slug, e.g. the bank v2 shards casmi-bank-v2-s1..s3 (scripts/build_bank_v2.py).

It registers one more entry of make_rrf_bank.BANKS, derived from the dataset slug (and adds its kernel slug to
make_rrf.OWN_SLUGS, which make_rrf.wait_requeue asserts), and calls make_rrf_bank.main with ``--bank <that entry>``;
every other argument passes through unchanged (notebook, push, wait, status, fetch and their options). The notebook is the v1 bank notebook (the bank setup cell finds bank_test.parquet in the attached dataset;
without bank_exclude_ik14.txt it runs on the full train.parquet, as v1).

    casmi-bank-v2-s1  ->  kernel casmi26-0527-bank-v2-s1, title "CASMI26 0527 bank v2 s1",
                          dataset <owner>/casmi-bank-v2-s1, notebook dist/kaggle/rrf/casmi26-0527-bank-v2-s1.ipynb

    python scripts/make_rrf_bank_v2.py notebook --dataset casmi-bank-v2-s1
    python -u scripts/make_rrf_bank_v2.py push --dataset casmi-bank-v2-s1 --wait --fetch --max-requeue 1
    python scripts/make_rrf_bank_v2.py fetch --dataset casmi-bank-v2-s1 --version-tag v1
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

OWNER = "ograhulrajkumar"
PREFIX = "casmi-bank-"


def bank_entry(dataset: str, owner: str = OWNER) -> tuple[str, dict]:
    """(BANKS key, BANKS entry) for a bank dataset slug ``[owner/]casmi-bank-<tag>``."""
    own, _, slug = dataset.rpartition("/")
    own = own or owner
    if not slug.startswith(PREFIX) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*[a-z0-9]", slug[len(PREFIX):] or "-"):
        raise ValueError(f"not a bank dataset slug: {dataset!r} (want {PREFIX}<tag>)")
    tag = slug[len(PREFIX):]
    kernel = f"casmi26-0527-bank-{tag}"
    title = "CASMI26 0527 bank " + tag.replace("-", " ")
    assert title.lower().replace(" ", "-") == kernel and len(kernel) <= 50, kernel
    return tag, {"slug": kernel, "title": title, "dataset": f"{own}/{slug}"}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, add_help=False)
    p.add_argument("--dataset", required=True, help="bank dataset slug, e.g. casmi-bank-v2-s1 (owner optional)")
    p.add_argument("--dataset-owner", default=OWNER)
    a, rest = p.parse_known_args(argv)
    if "--bank" in rest:
        p.error("--bank is set from --dataset")
    key = register(a.dataset, a.dataset_owner)
    import make_rrf_bank as mrb
    return mrb.main(list(rest) + ["--bank", key])


def register(dataset: str, owner: str = OWNER) -> str:
    """Add the bank to make_rrf_bank.BANKS and its kernel to make_rrf.OWN_SLUGS (runtime only); returns the key."""
    import make_rrf as mr
    import make_rrf_bank as mrb
    key, entry = bank_entry(dataset, owner)
    if key in mrb.BANKS and mrb.BANKS[key] != entry:
        raise ValueError(f"bank key {key!r} already means {mrb.BANKS[key]}")
    mrb.BANKS[key] = entry
    mr.OWN_SLUGS.add(entry["slug"])
    return key


if __name__ == "__main__":
    sys.exit(main())
