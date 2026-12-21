import csv
import json
from collections import Counter
from pathlib import Path

base = Path(__file__).parent
sample = json.loads((base / "pairs.json").read_text())
with (base / "decisions.tsv").open(encoding="utf-8") as file:
    decisions = list(csv.DictReader(file, delimiter="\t"))
assert len(sample) == len(decisions) == 40
assert [int(r["number"]) for r in decisions] == [r["number"] for r in sample] == list(range(1,41))
assert all(d["reason"] and d["decision"] in {"да","нет","спорно"} for d in decisions)
assert len({(r["pack"], r["sid"]) for r in sample}) == 40
assert all(len(r["pair"]) == 2 and r["pair"][0]["id"] != r["pair"][1]["id"] for r in sample)
assert Counter(r["pack"][-4:] for r in sample) == {str(y):8 for y in range(2022,2027)}
print("Регионов",len({r["pack"][:-5] for r in sample}))
print(Counter(d["decision"] for d in decisions))
