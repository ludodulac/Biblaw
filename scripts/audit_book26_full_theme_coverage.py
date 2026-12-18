#!/usr/bin/env python3
"""Sentinelle permanente : 26 psaumes de Gabriel, 846 versets JSON, 312+207 liens."""
from pathlib import Path
from collections import Counter
from normalize_pdf_word_spacing import normalize_document, THEMATIC_FIELDS
import json

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "data/thematic-index"
CORPUS = ROOT / "data/corpus/books/book-26"
NUMBERS = set(range(164, 190))
HISTORICAL, ADDED, VERSES = 312, 207, 846


def load(path):
    document = json.loads(path.read_text(encoding="utf-8"))
    # Preserve the frozen audit on disk; compare against its reviewed spacing correction only.
    if path.parent.name == "audits":
        return normalize_document(document, Counter(), THEMATIC_FIELDS)
    return document


def main() -> None:
    book = load(INDEX / "books/book-26.json")
    frozen = load(INDEX / "audits/book26-original-relations.json")
    parts = [
        load(INDEX / "audits/book26-enrichment-relations-part1.json"),
        load(INDEX / "audits/book26-enrichment-relations-part2.json"),
    ]
    added = {}
    for part in parts:
        assert part["book"] == 26 and part["archangel"] == "gabriel"
        for n, themes in part["psalms"].items():
            assert n not in added, (n, "duplicate part")
            added[n] = themes
    canonical = {
        x["themeId"]: x["canonicalLabel"]
        for x in load(INDEX / "theme-search-index.json")["themes"]
    }
    assert book["book"]["number"] == frozen["book"] == 26
    assert book["book"]["archangel"] == frozen["archangel"] == "gabriel"
    assert frozen["originalRelationCount"] == HISTORICAL
    assert set(map(int, frozen["psalms"])) == set(map(int, added)) == NUMBERS
    assert sum(map(len, added.values())) == ADDED
    assert len(book["psalmAnalyses"]) == 26

    audit = book["method"]["themeCoverageAudits"][-1]
    assert audit["scope"] == "book-26-psalms-164-189"
    assert (audit["originalRelationCount"], audit["addedRelationCount"],
            audit["verifiedVerseCount"]) == (HISTORICAL, ADDED, VERSES)
    assert audit["sourcePsalmsModified"] is False

    stats = {"psalms": 0, "verses": 0, "historical": 0, "added": 0}
    nonstandard = []
    seen_psalms = set()
    for analysis in book["psalmAnalyses"]:
        n = analysis["number"]
        assert n in NUMBERS and n not in seen_psalms, n
        seen_psalms.add(n)
        src = load(CORPUS / f"psalm-{n:03d}.json")
        assert src["id"] == analysis["recordId"]
        assert src["title"] == analysis["title"]
        assert src["archangel"] == "gabriel"
        nums = [v["number"] for v in src["verses"]]
        assert nums and nums == sorted(set(nums)), (n, "invalid verse numbering")
        if nums != list(range(1, len(nums) + 1)):
            nonstandard.append([n, nums[0], nums[-1]])
        valid = set(nums)
        stats["psalms"] += 1
        stats["verses"] += len(nums)

        historical, enriched = frozen["psalms"][str(n)], added[str(n)]
        assert not (set(historical) & set(enriched)), (n, "historical collision")
        seen = set()
        for relation in analysis["themes"]:
            tid = relation["themeId"]
            assert tid not in seen, (n, tid, "duplicate")
            seen.add(tid)
            assert tid in canonical, (n, tid, "noncanonical id")
            assert relation["importance"] in {"central", "important", "related"}
            assert relation["directness"] in {"direct", "symbolic", "editorial", "indirect", "contextual"}
            refs = relation["verseNumbers"]
            assert refs and len(refs) == len(set(refs)) and set(refs) <= valid, (n, tid, "bad verses")
            if tid in historical:
                assert relation == historical[tid], (n, tid, "historical relation changed")
                stats["historical"] += 1
            elif tid in enriched:
                assert relation == enriched[tid], (n, tid, "enriched relation changed")
                assert relation["label"] == canonical[tid]
                assert relation["teaching"].startswith("La Bible essénienne enseigne que ")
                assert len(relation["teaching"]) >= 75
                stats["added"] += 1
            else:
                raise AssertionError((n, tid, "unaccounted relation"))
        assert seen == set(historical) | set(enriched), (n, "missing/excess")
    assert seen_psalms == NUMBERS
    assert stats == {
        "psalms": 26, "verses": VERSES, "historical": HISTORICAL, "added": ADDED
    }, stats
    assert nonstandard == audit["sourceVerseNumberingNotes"] == [[186, 23, 50]]
    p186 = load(CORPUS / "psalm-186.json")
    assert len(p186["verses"]) == 28
    assert "Pr. 70." in p186["verses"][-1]["text"]
    assert not any(50 in t["verseNumbers"] for t in added["186"].values())
    assert any("186" in note for note in audit["documentaryCaveats"])
    print(
        f"BOOK26 PASS: 26 psalms (164–189), {VERSES} extracted verses, "
        f"{HISTORICAL} preserved, {ADDED} added, {HISTORICAL + ADDED} total. "
        "Psalm 186 extraction caveat flagged."
    )


if __name__ == "__main__":
    main()
