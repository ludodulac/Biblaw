#!/usr/bin/env python3
"""Repair reviewed word-spacing defects from PDF typography, not the wording.

Only complete, explicitly audited split forms are joined. In particular "Ô mon",
"À travers", initials and genuinely separated words are not joined.
The files themselves are repaired so the reader and every search use the same text.
The original PDF, identifiers, verses, numbering, page provenance and validation
statuses are never changed. Historical duplicate Psalm files are not regenerated.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# This list was reviewed against the corpus-wide inventory of separated capitals.
# Include the singular and abstract forms of Sages for subsequent extractions.
APPROVED = frozenset([
    "D ieu",
    "E ssénienne",
    "N ation",
    "L umière",
    "M ère",
    "A rchanges",
    "A rchange",
    "A nge",
    "A nges",
    "D ieux",
    "L a",
    "O uriel",
    "P ère",
    "E sséniens",
    "M ichaël",
    "B ien",
    "G abriel",
    "E ssénien",
    "É vangiles",
    "A rgent",
    "C hrétienne",
    "E nfants",
    "I l",
    "L e",
    "L ui",
    "S ages",
    "T erre",
    "É glise",
    "A lliance",
    "B iche",
    "B lanche",
    "B ouddha",
    "E nfant",
    "F ils",
    "G uérison",
    "I nitiation",
    "M amans",
    "N eige",
    "N om",
    "N énuphar",
    "P rotège",
    "P âque",
    "Q uébec",
    "S anté",
    "S i",
    "T radition",
    "T ravail",
    "V illage",
    "V illages",
    "É den",
    "Œ uvrer",
    "Œ uvrez",
    "L es",
    "R aphaël",
    "B ienveillance",
    "D ialogue",
    "S age",
    "S agesse"
])
SPLIT = re.compile(r"(?<!\w)([A-ZÀ-ÖØ-ÞŒ])[\t \u00a0\u202f]+([a-zà-öø-ÿœæ]+)\b")
SOURCE_FIELDS = {"title", "text", "summary", "documentTitle"}
THEMATIC_FIELDS = SOURCE_FIELDS | {"teaching", "excerpt", "quote", "quotation"}


def normalize_text(value: str, counts: Counter | None = None) -> str:
    def join(match: re.Match) -> str:
        first, rest = match.groups()
        pair = first + " " + rest
        if pair not in APPROVED:
            return match.group(0)
        if counts is not None:
            counts[pair] += 1
        return first + rest
    repaired = SPLIT.sub(join, value)
    if re.sub(r"\s+", "", repaired) != re.sub(r"\s+", "", value):
        raise ValueError("Word-spacing correction changed non-whitespace content")
    return repaired


def normalize_document(obj, counts: Counter, fields=SOURCE_FIELDS):
    if isinstance(obj, dict):
        return {key: (normalize_text(value, counts) if key in fields and isinstance(value, str)
                      else normalize_document(value, counts, fields))
                for key, value in obj.items()}
    if isinstance(obj, list):
        return [normalize_document(item, counts, fields) for item in obj]
    return obj


def source_paths(root: Path = ROOT):
    data = root / "data"
    return sorted(set((data / "corpus" / "books").rglob("*.json")) |
                  set((data / "notes").rglob("*.json")) |
                  set((data / "prayers").rglob("*.json")) |
                  {data / "annexes" / "textes.json", data / "annexes" / "notes.json"})


def process(paths, fields, check=False):
    totals = Counter()
    files_changed = 0
    for path in paths:
        original = json.loads(path.read_text(encoding="utf-8"))
        counts = Counter()
        repaired = normalize_document(original, counts, fields)
        if not counts:
            assert original == repaired
            continue
        assert repaired != original
        # A second pass must be a no-op, independently of the textual contents.
        repeat = Counter()
        assert normalize_document(repaired, repeat, fields) == repaired and not repeat
        files_changed += 1
        totals.update(counts)
        if not check:
            path.write_text(json.dumps(repaired, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return files_changed, totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if any reviewed split remains; never write files.")
    args = parser.parse_args()
    sources = source_paths()
    canonical = [p for p in sources if p.parent.parent == ROOT / "data" / "corpus" / "books" and p.name.startswith("psalm-")]
    assert len(canonical) == 1158, "Unexpected canonical Psalm population"
    source_files, source_counts = process(sources, SOURCE_FIELDS, args.check)
    thematic = sorted((ROOT / "data" / "thematic-index" / "books").glob("book-*.json"))
    thematic_files, thematic_counts = process(thematic, THEMATIC_FIELDS, args.check)
    print(f"PDF word spacing: {len(sources)} corpus files examined; {source_files} changed; {sum(source_counts.values())} corpus corrections")
    print(f"Canonical thematic documents: {len(thematic)} examined; {thematic_files} changed; {sum(thematic_counts.values())} corrections")
    for pair, count in sorted(source_counts.items(), key=lambda item: (-item[1], item[0])):
        print(f"  {pair} -> {pair.replace(' ', '')}: {count}")
    if args.check and (source_files or thematic_files):
        raise SystemExit("Reviewed PDF word-spacing defects remain")


if __name__ == "__main__":
    main()
