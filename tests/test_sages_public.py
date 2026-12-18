import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build_sages_public import concordance, render


def psalm(number, title, *verses, book=1):
    return {'id': f'book-{book:02}-psalm-{number:03}', 'book': {'number': book},
            'number': number, 'archangel': 'raphael', 'title': title,
            'verses': [{'text': verse} for verse in verses],
            'attachedPrayer': {'text': 'cercle des sages sagesse sage'}}


class SagesTest(unittest.TestCase):
    def test_literal_ranking_and_boundaries(self):
        records = [psalm(9, 'Sagesse', 'SAGESSE et sagesse. Le sage sage.'),
                   psalm(2, 'Le cercle des sages', 'Cercle\n des sages et sage.'),
                   psalm(1, 'Le sage', 'sagesse, sagesse.'),
                   psalm(3, 'Passage et sages', 'message, sages, sagement, ressagesse'),
                   psalm(4, 'Cercle', 'des sages', 'des sages. Le cercle est ici.')]
        groups = dict(concordance(records))
        self.assertEqual([(n, r['number']) for n, r in groups['Cercle des sages']], [(2, 2)])
        self.assertEqual([(n, r['number']) for n, r in groups['Sagesse']], [(3, 9), (2, 1)])
        self.assertEqual([(n, r['number']) for n, r in groups['Sage(s)']], [(3, 2), (2, 3), (2, 4), (2, 9), (1, 1)])

    def test_render_preserves_title_and_exact_record_link(self):
        page = render(concordance([psalm(64, 'Sagesse & sage <ici>', book=18)]))
        self.assertEqual(page.count('<h2>'), 3)
        self.assertLess(page.index('<h2>Cercle des sages</h2>'), page.index('<h2>Sagesse</h2>'))
        self.assertIn('index.html?psaume=book-18-psalm-064', page)
        self.assertIn('Raphaël psaume 64</a> — <span class="psalm-title">Sagesse &amp; sage &lt;ici&gt;</span> <span class="occurrences">(1 occurrence)</span>', page)
        self.assertIn('« cercle des sages », « sagesse » et « sage(s) »', page)
        self.assertIn('<h2>Sage(s)</h2>', page)
        self.assertNotIn('Sagesse &amp; sage &lt;ici&gt;</a>', page)
        repeated = render(concordance([psalm(64, 'Sage et sages', 'Un sage.', book=18)]))
        self.assertIn('<span class="occurrences">(3 occurrences)</span>', repeated)
        self.assertEqual(page.count('index.html?psaume='), 2)


    def test_sagesse_preview_matches_circle_size_and_preserves_every_link(self):
        records = [psalm(n, 'Cercle des sages' if n <= 3 else 'Sage',
                         'sagesse ' * (10 - n)) for n in range(1, 9)]
        page = render(concordance(records))
        circle, rest = page.split('<h2>Sagesse</h2>', 1)
        sagesse, sage = rest.split('<h2>Sage(s)</h2>', 1)
        preview, folded = sagesse.split('<details class="more-results">', 1)
        self.assertEqual(circle.count('<li>'), 3)
        self.assertEqual(preview.count('<li>'), 3)
        self.assertEqual(folded.count('<li>'), 5)
        self.assertIn('Voir tout', folded)
        self.assertIn('Voir moins', folded)
        self.assertNotIn('<details', sage)
        self.assertEqual(sage.count('<li>'), 8)
        self.assertEqual(page.count('index.html?psaume='), 19)
        self.assertLess(folded.index('psalm-004'), folded.index('psalm-008'))
        self.assertNotIn('<details open', sagesse)

    def test_no_expander_when_sagesse_fits_preview(self):
        page = render(concordance([psalm(1, 'Cercle des sages', 'sagesse')]))
        self.assertNotIn('<details', page)


if __name__ == '__main__':
    unittest.main()
