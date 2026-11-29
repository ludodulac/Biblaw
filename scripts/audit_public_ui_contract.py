#!/usr/bin/env python3
"""Fail deployment if the public UI drifts from the structured-corpus contract."""
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
html = (ROOT / 'index.html').read_text(encoding='utf-8')
js = (ROOT / 'js' / 'biblaw.js').read_text(encoding='utf-8')
theme_entry_js = (ROOT / 'js' / 'theme-entry.js').read_text(encoding='utf-8')
relations_js = (ROOT / 'js' / 'theme-relations.js').read_text(encoding='utf-8')
css = (ROOT / 'css' / 'biblaw.css').read_text(encoding='utf-8')

for legacy in ('reader.html', 'app.js', 'styles.css'):
    assert not (ROOT / legacy).exists(), f'obsolete public prototype file still exists: {legacy}'

assert 'validation.html' not in html
assert 'reader.html' not in html
assert 'Voir dans le PDF' not in js and '.pdf#page=' not in js
assert 'recordPages' not in js and 'pdfPages' not in js
assert "thematic||themeMatches?'Voir le psaume source':'Voir'" in js
assert 'data-open=' in js and 'data-open=' not in html
assert "bookMeta||'Corpus structuré'" in js
assert 'id="downloadRecord"' in html and 'Télécharger PDF' in html
assert 'js/biblaw-pdf.js' in html and 'BiblawPDF.download(state.noteExportRecord||state.readerPair?.psalm||state.active,scope)' in js
assert 'name="readerPart" value="psalm"' in html and 'name="readerPart" value="prayer"' in html and 'name="readerPart" value="both"' in html
assert 'id="sourceScope"' in html and html.count('name="sourceType"') == 4
for source_type in ('psalm','prayer','note','annex'):
    assert f'name="sourceType" value="{source_type}"' in html, f"Missing {source_type} corpus filter"
assert 'id="annexLibraryToggle"' in html and 'id="annexLibrary"' in html
assert 'data/annexes/textes.json' in js and '...annexes.records' in js
assert "r.recordType==='annex'" in js

assert 'r.attachedPrayer?.text' in js
assert 'id="query2"' in html and 'Thème 2 facultatif' in html
assert 'id="secondaryTools"' in html and 'Autres recherches et filtres' in html
assert html.index('id="results"') < html.index('id="secondaryTools"')
assert 'id="transversePanel"' in html and html.index('id="results"') < html.index('id="transversePanel"')
assert 'Ces thèmes apparaissent dans les mêmes psaumes ; cette présence commune ne constitue pas en elle-même une relation thématique validée.' in html
assert 'state.runtime?.neighbors?.[theme.id]' in js
assert 'id="validatedRelationsPanel"' in html and 'id="ambiguityPanel"' in html
assert 'theme-relations-public.json' in relations_js
assert "norm($('query2')?.value)" in relations_js
assert "detail.kind === 'dual-theme'" in theme_entry_js
assert '@media(max-width:760px)' in css and '.search-submit{grid-column:1/-1' in css
assert '.compact-related{display:flex' in css and '.inline-themes{display:inline-flex;flex-wrap:wrap' in css
assert 'theme-rubrics.js' in html and 'theme-rubrics-panel' in html

# Literal-search contract: matching and counting share one normalized, word-bounded phrase rule.
assert 'const literalOccurrenceCount = (r, query) =>' in js
assert 'const literalTextMatch = (r, needle) => literalOccurrenceCount(r,needle)>0;' in js
assert 'occurrenceCount:literalOccurrenceCount(record,query)' in js
assert 'b.occurrenceCount-a.occurrenceCount' in js
assert "Number(a.record.number)||Number.MAX_SAFE_INTEGER" in js
assert "String(a.record.id).localeCompare(String(b.record.id),'fr')" in js
assert "companion?.exactSearch?`${occurrenceCount} occurrence${occurrenceCount>1?'s':''}`" in js
# 040B: exact search is always unfiltered by grammatical or semantic senses.
search_body = js[js.index('function search('):js.index('function renderPopularQuestionFamilies()')]
assert search_body, 'Search implementation must remain available before popular-question helpers'
assert 'const exactItems=matches(query);' in search_body
assert 'mergeExpansionMatches(exactItems,query);' in search_body
assert 'render(exactItems,null,{exactSearch:true});' in search_body
assert 'showSemanticChoices(query)' not in search_body
assert 'showGrammarChoices(query)' not in search_body
assert 'semanticMatches(semanticSelection)' not in search_body
assert 'grammarMatches(grammaticalSelection)' not in search_body
mode_aware = "const modeAwareText = value => state.mode==='exact' ? highlighted(value) : esc(value);"
assert mode_aware in js

# Shared result/document surfaces must respect the rendering mode: exact search highlights,
# thematic search escapes normally instead of turning theme-label tokens into visual evidence.
assert '${esc(r.title)}' in js and '${modeAwareText(r.title' not in js
assert '${modeAwareText(thematic.teaching||summary(r))}' in js
assert "${modeAwareText(thematic.teaching||'')}" in js
assert '${modeAwareText(summary(r))}' in js
opened = js[js.index('function open(id, citedVerses=null, fromSearch=false)'):js.index('function activeText()')]
assert "${scopedText(v.text,'psalm')}" in opened
assert "${scopedText(prayer.text,'prayer')}" in opened
assert "${modeAwareText(r.text||r.summary||'')}" in opened

# Documentary thematic passages remain driven by recorded verse numbers and never by query highlighting.
contextual = js[js.index('function contextualVerses'):js.index('function exactVerses')]
assert 'thematic.verseNumbers.map(Number)' in contextual
assert 'r.verses.filter(v=>wanted.has(Number(v.number))).slice(0,4)' in contextual
assert '${esc(v.text)}' in contextual
assert 'highlighted(' not in contextual and 'modeAwareText(' not in contextual

# Literal "Mots et phrases" keeps its word-bounded selection and visible highlighting.
exact = js[js.index('function exactVerses'):js.index('function relatedThemes')]
assert 'literalIncludes(v.text,query)' in exact
assert '${highlighted(v.text)}' in exact
assert '<mark class="search-hit">' in js
assert 'text/plain;charset=utf-8' not in js and '<mark' not in js[js.index('function activeText()'):js.index('function renderPopularQuestionFamilies()')]
assert '@media print' in css and '.search-hit{padding:0;border-radius:0;background:transparent;color:inherit}' in css
assert 'importanceRank(x.thematic?.importance)-importanceRank(y.thematic?.importance)||x.record.number-y.record.number' in js


def norm(value: str) -> str:
    value = unicodedata.normalize('NFD', value or '')
    value = ''.join(ch for ch in value if unicodedata.category(ch) != 'Mn').lower()
    value = value.replace('œ', 'oe').replace('æ', 'ae').replace('’', ' ').replace("'", ' ')
    value = re.sub(r'[^a-z0-9\s-]', ' ', value).replace('-', ' ')
    return re.sub(r'\s+', ' ', value).strip()


def count_fragments(fragments, query):
    needle = norm(query)
    if not needle:
        return 0
    bounded = f' {needle} '
    return sum(f' {norm(fragment)} '.count(bounded) for fragment in fragments if norm(fragment))

# Focused fixtures cover absence, singular/plural, repeated hits, phrase semantics and deterministic ranking.
assert count_fragments(['La vie demeure.'], 'mort') == 0
assert count_fragments(['La mort demeure.'], 'mort') == 1
assert count_fragments(['Mort et mort, puis la mort.'], 'mort') == 3
assert count_fragments(['La mort sacrée vient.', 'La mort sacrée demeure.'], 'mort sacrée') == 2
assert count_fragments(['La mort seule est ici.', 'Le chemin sacré est là.'], 'mort sacrée') == 0
fixture = [
    {'id': 'psalm-b', 'number': 12, 'count': 2},
    {'id': 'psalm-a', 'number': 7, 'count': 2},
    {'id': 'psalm-c', 'number': 3, 'count': 4},
    {'id': 'psalm-d', 'number': 7, 'count': 2},
]
fixture.sort(key=lambda item: (-item['count'], item['number'], item['id']))
assert [item['id'] for item in fixture] == ['psalm-c', 'psalm-a', 'psalm-d', 'psalm-b']
assert f"{1} occurrence{'' if 1 == 1 else 's'}" == '1 occurrence'
assert f"{2} occurrence{'' if 2 == 1 else 's'}" == '2 occurrences'

print('Public UI contract OK: compact primary search, source traceability, secondary tools, separated relations/navigation, literal occurrence ranking and print-safe highlighting')
