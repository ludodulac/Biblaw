#!/usr/bin/env python3
"""Read-only inventory of single-capital PDF word splits in the current Biblaw corpus."""
from __future__ import annotations
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Include capital-starting OCR splits such as D ieu; exclude legitimate À preposition.
SPLIT = re.compile(r"(?<!\w)([A-ZÀ-ÖØ-ÞŒ])[\t \u00a0\u202f]+([a-zà-öø-ÿœæ]+)\b")
WORDS = re.compile(r"[^\W\d_]+", re.UNICODE)
FIELDS = {"title", "text", "summary", "documentTitle"}

def paths():
    data = ROOT / "data"
    return sorted(set((data / "corpus" / "books").rglob("*.json")) |
                  set((data / "notes").rglob("*.json")) |
                  set((data / "prayers").rglob("*.json")) |
                  {data / "annexes" / "textes.json", data / "annexes" / "notes.json"})

def fields(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in FIELDS and isinstance(value, str):
                yield key, value
            elif isinstance(value, (dict, list)):
                yield from fields(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from fields(item)

def main():
    all_counts = Counter()
    title_counts = Counter()
    freqs = Counter()
    sample = {}
    files = paths()
    for path in files:
        for field, value in fields(json.loads(path.read_text(encoding="utf-8"))):
            freqs.update(m.group(0).casefold() for m in WORDS.finditer(value))
            for match in SPLIT.finditer(value):
                first, rest = match.groups()
                if first == "À":
                    continue
                pair = first + " " + rest
                all_counts[pair] += 1
                if field in {"title", "documentTitle"}:
                    title_counts[pair] += 1
                sample.setdefault(pair, str(path.relative_to(ROOT)) + ": " + value[max(0, match.start()-26):match.end()+26])
    print(f"Files={len(files)} distinct_candidates={len(all_counts)} matches={sum(all_counts.values())}")
    for pair, count in sorted(all_counts.items(), key=lambda item: (-bool(title_counts[item[0]]), -item[1], item[0])):
        joined = pair.replace(" ", "")
        print(f"{pair} | {count} | titles={title_counts[pair]} | joined={freqs[joined.casefold()]} | {sample[pair]}")
if __name__ == "__main__":
    main()
