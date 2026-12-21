from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Set

def _normalize(text: str) -> str:
    text = text.lower()
    text = text.replace("е", "е")
    text = re.sub(r"[\u0301\u0300]", "", text)
    return text

def load_patterns(path: Path) -> Dict[str, List[re.Pattern]]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    out: Dict[str, List[re.Pattern]] = {}
    for rid, forms in raw.items():
        patterns = []
        for form in forms:
            form_norm = _normalize(form)
            escaped = re.escape(form_norm)
            pat = re.compile(rf"(?:^|[^а-яa-z]){escaped}[а-я]{{0,4}}(?:[^а-яa-z]|$)")
            patterns.append(pat)
        out[rid] = patterns
    return out

def mentioned_regions(text: str, patterns: Dict[str, List[re.Pattern]]) -> Set[str]:
    norm = _normalize(text)
    hits = set()
    for rid, pats in patterns.items():
        if any(p.search(norm) for p in pats):
            hits.add(rid)
    return hits

def count_once(text: str, patterns: Dict[str, List[re.Pattern]]) -> Dict[str, int]:
    return {rid: 1 for rid in mentioned_regions(text, patterns)}

if __name__ == "__main__":
    import sys
    pats = load_patterns(Path(__file__).parent / "region_patterns.json")
    sample = sys.stdin.read()
    print(json.dumps(sorted(mentioned_regions(sample, pats)), ensure_ascii=False))
