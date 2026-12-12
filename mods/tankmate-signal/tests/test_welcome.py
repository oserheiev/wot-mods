import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

from test_notifications import TRANSLATIONS, load_mod


class WelcomeTests(unittest.TestCase):
    def setUp(self):
        self.mod, _ = load_mod()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'config.json'
        self.mod._CONFIG_PATH = str(self.path)

    def test_welcome_covers_all_notification_languages_and_formats_both_input_modes(self):
        def catalog(name):
            return json.loads((TRANSLATIONS / (name + '-labels.json')).read_text(encoding='utf-8'))

        welcome, whisper, status = (catalog(name) for name in ('welcome', 'whisper', 'status'))
        battle_friends = catalog('battle-friend')
        self.assertEqual(set(welcome), set(status))
        for locale in status:
            with self.subTest(locale=locale):
                self.mod.getClientLanguage.return_value = locale
                self.mod._set_whisper_hotkey('Ctrl+T')
                payload = self.mod._welcome_payload()
                page_fields = ('contactsTitle', 'backLabel', 'nextLabel', 'allyLabel', 'enemyLabel')
                self.assertEqual([payload[key] for key in page_fields], welcome[locale]['page_labels'])
                self.assertTrue(all(payload[key].strip() for key in page_fields))
                self.assertEqual(payload['friendsTitle'], battle_friends[locale]['many'])
                self.assertEqual(payload['friends'], welcome[locale].get('battle_note', battle_friends[locale]['welcome']))
                self.assertTrue(all(payload[key].strip() for key in ('alerts', 'battle', 'gotIt')))
                self.assertEqual(len(payload['battleDetails']), 3)
                self.assertTrue(all(point.strip() for point in payload['battleDetails']))
                self.assertIn(whisper[locale]['settings_mods'], payload['settings'])
                self.assertIn(whisper[locale]['ready'], payload['message'])
                self.assertIn('Ctrl+T', payload['message'])
                self.mod._set_whisper_hotkey('')
                mouse_only = self.mod._welcome_payload()['message']
                self.assertIn(whisper[locale]['ready'], mouse_only)
                self.assertNotIn('Ctrl+T', mouse_only)

    def test_texts_say_what_stays_unchanged_with_xvm_in_every_language(self):
        catalog = json.loads((TRANSLATIONS / 'battle-friend-labels.json').read_text(encoding='utf-8'))
        welcome = json.loads((TRANSLATIONS / 'welcome-labels.json').read_text(encoding='utf-8'))
        self.mod._whisper_hotkey_label = 'ALT+T'
        for locale, strings in catalog.items():
            with self.subTest(locale=locale):
                self.mod.getClientLanguage = lambda locale=locale: locale
                self.assertEqual(self.mod._battle_friend_strings()['roster_highlight'], strings['roster_highlight'])
                with patch.dict(sys.modules, {'xvm_main': ModuleType('xvm_main')}):
                    shown = self.mod._battle_friend_strings()
                    payload = self.mod._welcome_payload()
                for key in ('roster_highlight', 'battle_vehicle_highlight'):
                    self.assertNotEqual(strings['xvm_' + key], strings[key])
                    self.assertEqual(shown[key], strings['xvm_' + key])
                self.assertEqual(payload['friends'], strings['xvm_welcome'])
                first = welcome[locale].get('battle_points', [strings['battle_announcement']])[0]
                self.assertEqual(payload['battleDetails'], [first, strings['xvm_battle_vehicle_highlight']])

    def test_welcome_uses_same_locale_aliases_as_notification_text(self):
        for locale, canonical in (('pl-PL', 'pl'), ('zh-Hant', 'zh-tw'), ('zh-SG', 'zh-cn')):
            with self.subTest(locale=locale):
                self.mod.getClientLanguage.return_value = canonical
                expected = self.mod._welcome_payload()
                self.mod.getClientLanguage.return_value = locale
                actual = self.mod._welcome_payload()
                for field in ('contactsTitle', 'backLabel', 'nextLabel', 'message', 'settings', 'gotIt'):
                    self.assertEqual(actual[field], expected[field])

    def test_only_explicit_true_skips_the_welcome_on_future_launches(self):
        for value, expected in ((None, False), ('true', False), (False, False), (True, True)):
            with self.subTest(value=value):
                self.path.write_text(json.dumps({'welcome_read': value}))
                self.mod._load_settings()
                self.assertIs(self.mod._welcome_read, expected)

    def test_acknowledgement_preserves_other_config_and_reloads(self):
        self.path.write_text(json.dumps({'whisper_hotkey': 'ALT+T', 'dev_mode': True, 'other': 42}))
        self.assertTrue(self.mod._acknowledge_welcome())
        self.assertEqual(json.loads(self.path.read_text()), {
            'whisper_hotkey': 'ALT+T', 'dev_mode': True, 'other': 42, 'welcome_read': True})
        self.mod._welcome_read = False
        self.mod._load_settings()
        self.assertTrue(self.mod._welcome_read)

    def test_failed_acknowledgement_does_not_mark_read(self):
        with patch.object(self.mod, '_save_config', side_effect=OSError('read only')):
            self.assertFalse(self.mod._acknowledge_welcome())
        self.assertFalse(self.mod._welcome_read)
        self.mod.SystemMessages.pushMessage.assert_called_once()

    def test_preview_uses_field_comms_and_current_or_disabled_binding(self):
        self.mod.getClientLanguage.return_value = 'unknown'
        self.mod.ResMgr.isFile.side_effect = lambda path: '-en-' in path
        self.mod._set_whisper_hotkey('ALT+T')
        payload = self.mod._welcome_payload()
        self.assertIn('Alt+T', payload['message'])
        self.assertEqual(payload['contactsTitle'], 'Alerts and messages')
        self.assertTrue(payload['contactBanner']['images'][0]['path'].endswith('plate-comms-online.png'))
        action = next(layer for layer in payload['contactBanner']['images'] if layer.get('role') == 'whisper')
        self.assertIn('text-en-ready', action['path'])
        hint = next(label for label in payload['contactBanner']['labels'] if label['role'] == 'whisperHotkey')
        self.assertEqual(hint['text'], 'Alt+T')
        self.mod._set_whisper_hotkey('')
        payload = self.mod._welcome_payload()
        hint = next(label for label in payload['contactBanner']['labels'] if label['role'] == 'whisperHotkey')
        self.assertEqual(hint['text'], '')
        self.assertNotIn('press', payload['message'])
