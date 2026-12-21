import argparse, json, gzip
from pathlib import Path
import pandas as pd
from region_mention import load_patterns, mentioned_regions

def iter_records(root: Path):
    for fp in sorted(root.rglob("*.json*")):
        opener = gzip.open if fp.suffix == ".gz" else open
        with opener(fp, "rt", encoding="utf-8") as f:
            for line in f:
                try:
                    yield json.loads(line)
                except Exception:
                    continue

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--federal-dir", required=True, type=Path)
    ap.add_argument("--patterns", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    pats = load_patterns(args.patterns)
    rows = []
    for rec in iter_records(args.federal_dir):
        hits = mentioned_regions(rec.get("text", ""), pats)
        for rid in hits:
            rows.append((rid, rec["channel"], rec["ts"], rec.get("id")))
    df = pd.DataFrame(rows, columns=["region_id", "channel", "ts", "msg_id"])
    df["ts"] = pd.to_datetime(df["ts"])
    df = df.sort_values(["region_id", "ts"])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(args.out, index=False)
    print(f"Wrote {len(df):,} F-stream entries to {args.out}")

if __name__ == "__main__":
    main()
