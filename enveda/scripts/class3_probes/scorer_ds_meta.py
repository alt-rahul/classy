"""Probe: metadata, file lists and descriptions of public model datasets (read only).

    python scripts/class3_probes/scorer_ds_meta.py OUT_DIR owner/slug [owner/slug ...]
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kaggle_common as kc

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for ref in sys.argv[2:]:
    own, slug = ref.split("/")
    rec = {"ref": ref}
    try:
        rec["info"] = kc.rpc("datasets.DatasetApiService", "GetDataset", {"ownerSlug": own, "datasetSlug": slug})
    except Exception as e:
        rec["info_err"] = str(e)[:300]
    try:
        rec["files"] = kc.rpc("datasets.DatasetApiService", "ListDatasetFiles",
                              {"ownerSlug": own, "datasetSlug": slug, "pageSize": 200})
    except Exception as e:
        rec["files_err"] = str(e)[:300]
    (out / f"{own}__{slug}.json").write_text(json.dumps(rec, indent=1))
    i = rec.get("info", {})
    print("=" * 100); print(ref, "|", i.get("title"), "| bytes", i.get("totalBytes"), "| upd", i.get("lastUpdated"),
          "| dl", i.get("downloadCount"), "| lic", i.get("licenseName"))
    print("SUB:", i.get("subtitle"))
    print("DESC:", (i.get("description") or "")[:3000])
    for f in (rec.get("files", {}).get("datasetFiles") or rec.get("files", {}).get("files") or [])[:60]:
        print("   ", f.get("name"), f.get("totalBytes"))
    if "info_err" in rec or "files_err" in rec:
        print("ERR", rec.get("info_err"), rec.get("files_err"))
