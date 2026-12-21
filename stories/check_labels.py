from collections import Counter
import json
from pathlib import Path
import sys

folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/"tg_analysis/results"
counts=Counter()
for file in sorted(folder.glob("otbor_*.json")):
    counts["files"]+=1
    for row in json.loads(file.read_text(encoding="utf-8-sig")):
        flags=[row[k] for k in ("threat","urgency","uncertainty","local")]
        assert all(x in [0,1,None] for x in flags)
        expected=None if None in flags else int(all(flags))
        if expected != row["crisis"]:
            raise ValueError((file.name,row["id"]))
        counts[str(expected)]+=1
if not counts:
    raise SystemExit("Укажите папку с otbor_*.json")
print(counts)
