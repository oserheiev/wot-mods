import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/python'))
from frontline_labels import select_labels


class FrontlineLabelsTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT / 'src/translations/frontline-labels.json').read_text(encoding='utf-8'))

    def test_every_supported_language_supplies_every_visible_label(self):
        common = ROOT.parent / 'tankmate-signal/src/translations/welcome-labels.json'
        supported = json.loads(common.read_text(encoding='utf-8'))
        self.assertEqual(set(self.catalog), set(supported))
        expected = set('intro battleValue checkDistance saveError distanceFormat '
                       'enabledLabel modsLabel gotIt showWelcome legendCurrent legendLastKnown legendOutline'.split())
        for language, labels in self.catalog.items():
            with self.subTest(language=language):
                self.assertEqual(set(labels), expected)
                self.assertTrue(all(isinstance(value, str) and value.strip() for value in labels.values()))
                distance = labels['distanceFormat'].format(distance=100)
                self.assertIn('100', distance)

    def test_regional_and_script_aliases_and_english_fallback(self):
        for language, expected in (('uk-UA', 'uk'), ('pt_BR', 'pt'), ('zh-Hant-TW', 'zh-tw'),
                                   ('zh-SG', 'zh-cn'), ('zh-Hans-CN', 'zh-cn'), ('invalid', 'en'), (None, 'en')):
            with self.subTest(language=language):
                self.assertIs(select_labels(self.catalog, language), self.catalog[expected])
