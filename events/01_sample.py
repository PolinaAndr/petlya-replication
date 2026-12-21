import csv
import gzip
import json
from hashlib import sha256
from pathlib import Path
from collections import Counter

root = Path.home() / "tg_analysis"
out = Path(__file__).parent
manifest = Path.home() / "Downloads/results_v3/tables/table1_story_features.csv"
pool = {}
counts = Counter()
with manifest.open(encoding="utf-8-sig") as file:
    for row in csv.DictReader(file):
        key = row["reg"] + "_" + row["yr"]
        pool.setdefault(key, {})[int(row["sid"])] = int(row["n_pub"])
sample = []
for key, expected in sorted(pool.items()):
    chains = root / "results" / f"sujety_{key}.json"
    pack = root / "packs" / f"{key}.json.gz"
    if not chains.exists() or not pack.exists():
        continue
    for sid, ids in enumerate(json.loads(chains.read_text()), 1):
        if sid in expected and len(ids) >= 2:
            digest = sha256(f"20dec|{key}|{sid}".encode()).hexdigest()
            sample.append((digest, key, sid, ids, expected[sid]))
records = []
for digest, key, sid, ids, n in sorted(sample):
    year = key[-4:]
    if counts[year] >= 8:
        continue
    with gzip.open(root / "packs" / f"{key}.json.gz", "rt") as file:
        events = {str(event["id"]):event for event in json.load(file)}
    if any(str(i) not in events for i in ids):
        continue
    if sum(events[str(i)]["n"] for i in ids) != n:
        continue
    pair = [events[str(i)] for i in ids[:2]]
    records.append(dict(number=len(records)+1, pack=key, sid=sid, n_pub=n,
                        chain_length=len(ids), pair=pair))
    counts[year] += 1
print(len(sample), counts)
(out / "pairs.json").write_text(json.dumps(records, ensure_ascii=False, indent=2))
