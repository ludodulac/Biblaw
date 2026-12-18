import json
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from normalize_pdf_word_spacing import normalize_document, normalize_text

class PdfSpacingTest(unittest.TestCase):
    def test_examples(self):
        for before, after in [
            ("Le cercle des S ages", "Le cercle des Sages"),
            ("La N ation E ssénienne", "La Nation Essénienne"),
            ("Garde ton A nge et D ieu", "Garde ton Ange et Dieu"),
            ("Les A rchanges, l’É glise", "Les Archanges, l’Église"),
            ("d’O uriel, M ichaël, R aphaël", "d’Ouriel, Michaël, Raphaël"),
            ("La S agesse d'un S age", "La Sagesse d'un Sage"),
            ("N\u00a0ation", "Nation"),
        ]:
            self.assertEqual(normalize_text(before), after)
    def test_preserve_real_spaces(self):
        for text in ["Ô mon Dieu", "À travers la vie", "A chaque fois", "Y a-t-il",
                     "L révélés", "E à Terranova", "La lumière", "D ieuxième", "a nge"]:
            self.assertEqual(normalize_text(text), text)
    def test_document_invariants(self):
        original = {"id":"book-41-psalm-283", "title":"Le corps de la N ation", "number":283,
                    "source":{"pdfPages":[4210]}, "validation":{"status":"validated"},
                    "verses":[{"number":1,"text":"D ieu et les A nges", "sourcePages":[4210]}],
                    "noteIds":["note-001"], "attachedPrayer":{"text":"Ô mon D ieu"}}
        counts = Counter()
        changed = normalize_document(original, counts)
        self.assertEqual(changed["title"], "Le corps de la Nation")
        self.assertEqual(changed["verses"][0]["text"], "Dieu et les Anges")
        self.assertEqual(changed["attachedPrayer"]["text"], "Ô mon Dieu")
        self.assertEqual(sum(counts.values()), 4)
        for key in ["id","number","source","validation","noteIds"]:
            self.assertEqual(changed[key], original[key])
        self.assertEqual(changed["verses"][0]["number"], 1)
        self.assertEqual(changed["verses"][0]["sourcePages"], [4210])
        self.assertEqual(normalize_document(changed, Counter()), changed)

if __name__ == "__main__":
    unittest.main()
