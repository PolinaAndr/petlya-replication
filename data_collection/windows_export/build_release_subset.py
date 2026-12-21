from __future__ import annotations
import csv, json, os, shutil
from collections import defaultdict
from pathlib import Path

def load_included(stories_csv: Path):
    out = defaultdict(set)
    with stories_csv.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            region = row.get("reg") or row.get("region_id")
            year = row.get("yr") or row.get("year")
            sid = int(row.get("sid") or row.get("story_id"))
            out[(region, str(year))].add(sid)
    return out

def main():
    raw_root = Path(os.environ["PETLYA_RAW_ROOT"])
    vec_root = Path(os.environ["PETLYA_VECTORS_ROOT"])
    stories = Path(os.environ["PETLYA_STORIES_CSV"])
    out_root = Path(os.environ["PETLYA_RELEASE_OUT"])

    included = load_included(stories)
    out_root.mkdir(parents=True, exist_ok=True)

    manifest = []
    for (region, year), sids in sorted(included.items()):
        src_raw = raw_root / year / f"{region}.jsonl.gz"
        src_vec = vec_root / year / f"{region}.npz"
        for src in (src_raw, src_vec):
            if not src.exists():
                print(f"MISSING {src}")
                continue
            tgt = out_root / src.relative_to(src.parent.parent)
            tgt.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(src, tgt) if not tgt.exists() else None
            except OSError:
                shutil.copy2(src, tgt)
            manifest.append({
                "region_id": region,
                "year": year,
                "kind": "raw" if src.suffix == ".gz" else "vectors",
                "file": str(tgt.relative_to(out_root)),
                "story_ids_included": sorted(sids),
            })

    with (out_root / "MANIFEST.json").open("w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"Release built at {out_root}. Files: {len(manifest)}")

if __name__ == "__main__":
    main()
