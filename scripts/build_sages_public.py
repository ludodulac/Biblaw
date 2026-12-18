#!/usr/bin/env python3
"""Generate the literal concordance of the Circle of the Sages from canonical Psalms."""
from __future__ import annotations

import json
import re
import unicodedata
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / 'data' / 'corpus' / 'books'
ARCHANGELS = {'michael': 'Michaël', 'raphael': 'Raphaël', 'gabriel': 'Gabriel', 'ouriel': 'Ouriel'}
GROUPS = (
    ('Cercle des sages', re.compile(r'\bcercle\s+des\s+sages\b')),
    ('Sagesse', re.compile(r'\bsagesse\b')),
    ('Sage(s)', re.compile(r'\bsages?\b')),
)


def normalize(text: str) -> str:
    return ''.join(char for char in unicodedata.normalize('NFKD', text.casefold())
                   if not unicodedata.combining(char))


def concordance(records: list[dict]) -> list[tuple[str, list[tuple[int, dict]]]]:
    """Count each literal hit in title and verses, never in attached prayers or metadata."""
    groups = [(label, []) for label, _ in GROUPS]
    for record in records:
        fragments = [normalize(record['title']), *(normalize(v['text']) for v in record['verses'])]
        for (_, pattern), (_, matches) in zip(GROUPS, groups):
            count = sum(len(pattern.findall(fragment)) for fragment in fragments)
            if count:
                matches.append((count, record))
    for _, matches in groups:
        matches.sort(key=lambda hit: (-hit[0], hit[1]['book']['number'], hit[1]['number'], hit[1]['id']))
    return groups


PAGE_START = '''<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#ffffff">
  <title>Cercle des sages — Biblaw</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; background: #fff; color: #292722; font: 16px/1.5 Inter, system-ui, sans-serif; }
    header { display: flex; align-items: center; flex-wrap: wrap; gap: .75rem; padding: .75rem 1rem; border-bottom: 1px solid #e7dfd2; }
    header a { flex: none; }
    h1 { margin: 0; font-size: 1.1rem; font-weight: 650; }
    main { max-width: 720px; margin: auto; padding: 1rem 1rem 3rem; }
    section + section { margin-top: 2rem; }
    h2 { font: 650 1.4rem/1.3 Georgia, serif; margin: 0 0 .5rem; color: #32281d; }
    ul { list-style: none; margin: 0; padding: 0; }
    li { border-bottom: 1px solid #eee8df; min-height: 44px; padding: .6rem 0; overflow-wrap: anywhere; }
    a { color: #80571f; text-decoration: underline; text-underline-offset: .15em; }
    li a.reference { display: inline; touch-action: pan-y; }
    li a:hover { color: #4a3212; }
    a:focus-visible { outline: 2px solid #80571f; outline-offset: 3px; }
    .reference { white-space: nowrap; font-weight: 650; }
    .occurrences { color: #6b6256; font-size: .9em; white-space: nowrap; }
    .intro { margin: 0 0 1.4rem; }
    details.more-results > summary {
      cursor: pointer; touch-action: pan-y; color: #80571f; font-weight: 650;
      padding: .8rem 0; min-height: 44px; background: #fff;
    }
    details.more-results > summary:focus-visible { outline: 2px solid #80571f; outline-offset: 3px; }
    details.more-results[open] > summary { position: sticky; top: 0; z-index: 1; border-bottom: 1px solid #e7dfd2; }
    details.more-results:not([open]) .collapse-label,
    details.more-results[open] .expand-label { display: none; }
  </style>
</head>
<body>
  <header><a href="index.html">← Biblaw</a><h1>Cercle des sages</h1></header>
  <main>
    <p class="intro">Les psaumes ci-dessous sont classés par ordre d’occurrence des termes « cercle des sages », « sagesse » et « sage(s) ».</p>
'''


def render_list(matches: list[tuple[int, dict]]) -> list[str]:
    lines = ['      <ul>']
    for count, record in matches:
        record_id = record['id']
        if not re.fullmatch(r'book-\d{2}-psalm-\d{3}', record_id):
            raise ValueError(f'Invalid reader link: {record_id}')
        reference = f"{ARCHANGELS[record['archangel']]} psaume {record['number']}"
        occurrence_label = f"{count} occurrence" + ("s" if count != 1 else "")
        lines.append(f'        <li><a class="reference" href="index.html?psaume={record_id}">{escape(reference)}</a> — <span class="psalm-title">{escape(record["title"])}</span> <span class="occurrences">({occurrence_label})</span></li>')
    lines.append('      </ul>')
    return lines


def render(groups: list[tuple[str, list[tuple[int, dict]]]]) -> str:
    lines = [PAGE_START.rstrip()]
    preview_limit = max(1, len(dict(groups).get('Cercle des sages', [])))
    for label, matches in groups:
        lines.append(f'    <section><h2>{escape(label)}</h2>')
        if label == 'Sagesse' and len(matches) > preview_limit:
            lines.extend(render_list(matches[:preview_limit]))
            lines.extend([
                '      <details class="more-results">',
                '        <summary><span class="expand-label">Voir tout</span><span class="collapse-label">Voir moins</span></summary>',
            ])
            lines.extend(render_list(matches[preview_limit:]))
            lines.append('      </details>')
        else:
            lines.extend(render_list(matches))
        if not matches:
            lines.append('      <p>Aucun psaume ne contient ce terme.</p>')
        lines.append('    </section>')
    lines.append('  </main>\n</body>\n</html>')
    return '\n'.join(lines) + '\n'


def generate(destination: Path) -> dict:
    files = sorted(CORPUS.glob('book-*/psalm-*.json'))
    records = [json.loads(path.read_text(encoding='utf-8')) for path in files]
    records = [record for record in records if record['recordType'] == 'psalm']
    ids = {record['id'] for record in records}
    if len(records) != 1158 or len(ids) != len(records):
        raise ValueError('Expected 1,158 distinct canonical Psalms')
    # All links must address records actually available in the public Psalm reader.
    browser = json.loads((ROOT / 'data' / 'browser-search-catalog.json').read_text(encoding='utf-8'))
    published = {record['id'] for record in browser['records'] if record['recordType'] == 'psalm'}
    if published != ids:
        raise ValueError('Canonical Psalms and public Psalm reader are out of sync')
    groups = concordance(records)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(render(groups), encoding='utf-8')
    stats = {'psalms': len(records), **{label: len(matches) for label, matches in groups}}
    print('Circle of the Sages concordance:', stats)
    return stats


if __name__ == '__main__':
    generate(ROOT / '_site' / 'cercle-des-sages.html')
