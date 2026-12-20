import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from test_notifications import TRANSLATIONS, load_mod

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'shared/mod-ui'))
from mod_ui import SettingsRegistry


class ModsSettingsTests(unittest.TestCase):
    def setUp(self):
        self.mod, _ = load_mod()
        self.mod._set_whisper_hotkey("CTRL+T")
        self.window = SimpleNamespace(flashObject=Mock())
        self.panel = self.mod.ModsSettings(self.window)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "configs" / "tankmate_signal.json"
        self.mod._CONFIG_PATH = str(self.path)

    def test_apply_persists_mod_settings_without_losing_other_config(self):
        self.path.parent.mkdir()
        self.path.write_text(json.dumps({"whisper_hotkey": "CTRL+T", "other": 42}))
        self.panel.stage("ALT+T")
        self.panel.on_change({"action": "enabled", "value": False})
        self.panel.on_change({"action": "banner_style", "index": 1})
        self.assertTrue(self.mod._enabled)
        self.assertEqual(self.mod._banner_style, "classic")
        self.assertEqual(self.mod._whisper_hotkey_label, "Ctrl+T")

        self.assertTrue(self.panel.apply())

        self.assertEqual(json.loads(self.path.read_text()),
                         {"whisper_hotkey": "Alt+T", "enabled": False, "banner_style": "21", "other": 42})
        self.assertEqual(self.mod._whisper_hotkey, (20, {"ALT"}))
        self.assertFalse(self.mod._enabled)
        self.mod._enabled = True
        self.mod._banner_style = "classic"
        self.mod._load_settings()
        self.assertFalse(self.mod._enabled)
        self.assertEqual(self.mod._banner_style, "21")
        self.assertFalse(self.panel.dirty)

    def test_banner_options_and_config_fallback(self):
        self.panel.sync_ui()
        payload = self.window.flashObject.as_setTankmateSettings.call_args.args[0]
        self.assertEqual(len(set(payload["bannerStyleLabels"])), 13)
        self.assertEqual(payload["bannerStyleLabels"][1], "Service alert")
        self.assertEqual(payload["bannerStyleLabels"][8:],
                         ["Field comms", "Contact list", "Garage notice", "Battle ticker", "Top announcement"])
        self.assertEqual(payload["bannerStyle"], 0)
        locales = json.loads((TRANSLATIONS / "status-labels.json").read_text(encoding="utf-8"))
        for locale in locales:
            with self.subTest(locale=locale):
                self.mod.getClientLanguage.return_value = locale
                self.panel.sync_ui()
                localized = self.window.flashObject.as_setTankmateSettings.call_args.args[0]
                labels = localized["bannerStyleLabels"]
                self.assertEqual(len(set(labels)), 13)
                self.assertTrue(all(label and not label[0].isdigit() for label in labels))
                self.assertTrue(localized["bannerSizeLabel"])
        for invalid in (-1, 13, True, 2.5, "2", None):
            self.panel.on_change({"action": "banner_style", "index": invalid})
            self.assertFalse(self.panel.dirty)
        self.path.parent.mkdir()
        for invalid in ("24", "26", "28", "33", "38", "39", "40", "missing-style", ["service"], False):
            self.path.write_text(json.dumps({"banner_style": invalid}))
            self.mod._load_settings()
            self.assertEqual(self.mod._banner_style, "classic")
        self.panel.on_change({"action": "banner_style", "index": 8})
        self.assertTrue(self.panel.apply())
        self.mod._load_settings()
        self.assertEqual(self.mod._banner_style, "comms")

    def test_battle_switches_stage_independently_and_persist_only_on_apply(self):
        self.path.parent.mkdir()
        self.path.write_text(json.dumps({"whisper_hotkey": "CTRL+T", "other": 9}))
        self.mod._load_settings()
        self.panel.sync_ui()
        state = self.window.flashObject.as_setTankmateSettings.call_args.args[0]
        self.assertEqual((state['contactsHeading'], state['battleHeading']), ('Contacts', 'In battle'))
        self.assertEqual([option['key'] for option in state['featureOptions']], [
            'presence_alerts', 'battle_announcement', 'roster_highlight', 'battle_vehicle_highlight',
        ])
        self.panel.on_change({"action": "feature", "key": "battle_vehicle_highlight", "value": False})
        self.assertTrue(self.panel.dirty)
        self.assertTrue(self.mod._features["battle_vehicle_highlight"])
        self.panel.close()
        self.assertNotIn("battle_vehicle_highlight", json.loads(self.path.read_text()))

        panel = self.mod.ModsSettings(self.window)
        panel.on_change({"action": "feature", "key": "presence_alerts", "value": False})
        self.assertTrue(panel.apply())
        self.assertFalse(panel.dirty)
        self.mod._load_settings()
        self.assertFalse(self.mod._features["presence_alerts"])
        self.assertTrue(self.mod._features["battle_vehicle_highlight"])
        self.assertTrue(self.mod._features["battle_announcement"])
        self.assertEqual(json.loads(self.path.read_text())["other"], 9)

    def test_combined_vehicle_highlight_preserves_legacy_opt_out_until_changed(self):
        self.path.parent.mkdir()
        for legacy_key in ("battle_markers", "enemy_outline"):
            self.path.write_text(json.dumps({legacy_key: False}))
            self.mod._load_settings()
            self.assertFalse(self.mod._features["battle_vehicle_highlight"])
        panel = self.mod.ModsSettings(self.window)
        panel.on_change({"action": "feature", "key": "battle_vehicle_highlight", "value": True})
        self.assertTrue(panel.apply())
        self.mod._load_settings()
        self.assertTrue(self.mod._features["battle_vehicle_highlight"])

    def test_classic_inline_status_and_divider_follow_the_hud_in_both_states(self):
        class Panel(SimpleNamespace):
            @property
            def width(self):
                return self.size[0]

            @property
            def height(self):
                return self.size[1]

        self.mod.GUI.Simple = Mock(side_effect=lambda path: Panel(textureName=path, addChild=Mock()))
        self.mod.GUI.Simple.eHAnchor = SimpleNamespace(LEFT=1)
        self.mod.GUI.Simple.eVAnchor = SimpleNamespace(TOP=1)
        for online in (True, False):
            with self.subTest(online=online):
                hud = self.mod.NotificationPlate("Example", online, 0, clan_tag="CLAN", preview=True)
                hud.move((-1.0, 1.0, 0.0), 1.0)
                sample = self.mod._classic_banner_sample(online, "Example", "[CLAN]", "Ctrl+T")
                self.assertEqual((sample["width"], sample["height"]), (hud.width, hud.height))
                for component in (hud.profile, hud.status, hud.rule):
                    image = next(layer for layer in sample["images"] if layer["path"] == component.textureName)
                    self.assertEqual((image["x"], image["y"]), component.position[:2])
                self.assertEqual((sample["labels"][0]["x"], sample["labels"][0]["y"]), hud.name.position[:2])

    def test_enabled_defaults_on_and_accepts_only_boolean_config(self):
        self.path.parent.mkdir()
        for value, expected in ((None, True), ("false", True), (False, False), (True, True)):
            with self.subTest(value=value):
                data = {} if value is None else {"enabled": value}
                self.path.write_text(json.dumps(data))
                self.mod._load_settings()
                self.assertIs(self.mod._enabled, expected)

    def test_preview_uses_own_identity_while_disabled_and_does_not_change_settings(self):
        self.mod._enabled = False
        self.panel = self.mod.ModsSettings(self.window)
        self.mod._on_settings_opened()
        self.mod.getPlayerName.return_value = "OwnNickname"
        self.mod.getPlayerDatabaseID.return_value = 41
        self.mod._presence.users_storage.getUser.return_value = SimpleNamespace(
            getClanInfo=lambda: SimpleNamespace(abbrev="CLAN"))
        self.mod.NotificationPlate = Mock(side_effect=[Mock(), Mock()])

        self.panel.on_change({"action": "banner_style", "index": 1})
        self.panel.on_change({"action": "preview_banner", "online": True})
        self.panel.on_change({"action": "preview_banner", "online": False})

        online, offline = (entry.args for entry in self.mod.NotificationPlate.call_args_list)
        self.assertEqual(("OwnNickname", True, 0), online[:3])
        self.assertEqual(("OwnNickname", False, 0), offline[:3])
        self.assertEqual(["CLAN", "CLAN"], [call.kwargs['clan_tag'] for call in self.mod.NotificationPlate.call_args_list])
        self.assertTrue(all(call.kwargs.get('preview') for call in self.mod.NotificationPlate.call_args_list))
        self.assertTrue(all(call.kwargs.get('style') == '21'
                            for call in self.mod.NotificationPlate.call_args_list))
        self.assertTrue(self.panel.dirty)
        self.assertEqual(self.mod._banner_style, "classic")
        self.assertFalse(self.mod._visible_popups)
        self.assertFalse(self.path.exists())
        last_preview = self.mod._preview_popup
        self.panel.close()
        last_preview.hide.assert_called_once()
        self.assertIsNone(self.mod._preview_popup)

    def test_inline_preview_shows_staged_style_and_shortcut_in_both_states(self):
        self.mod.getPlayerName.return_value = "OwnNickname"
        self.mod.getPlayerDatabaseID.return_value = 41
        self.mod._presence.users_storage.getUser.return_value = SimpleNamespace(
            getClanInfo=lambda: SimpleNamespace(abbrev="CLAN"))
        self.mod.getClientLanguage.return_value = "en"
        self.panel.on_change({"action": "banner_style", "index": 1})
        self.panel.stage("ALT+T")
        self.panel.sync_ui()

        payload = self.window.flashObject.as_setTankmateSettings.call_args.args[0]
        online, offline = payload["bannerPreviews"]
        self.assertTrue(online["images"][0]["path"].endswith("plate-21-online.png"))
        self.assertTrue(offline["images"][0]["path"].endswith("plate-21-offline.png"))
        self.assertIn("Alt+T", [label["text"] for label in online["labels"]])
        self.assertNotIn("Alt+T", [label["text"] for label in offline["labels"]])
        self.assertEqual(online["labels"][0]["text"], "OwnNickname")
        self.assertEqual(online["labels"][0]["clan"], "[CLAN]")
        self.assertEqual(self.mod._banner_style, "classic")
        self.assertEqual(self.mod._whisper_hotkey_label, "Ctrl+T")

    def test_open_hud_preview_refreshes_with_pending_style_and_hotkey(self):
        self.mod._on_settings_opened()
        self.mod.NotificationPlate = Mock(side_effect=lambda *args, **kwargs: Mock(online=args[1]))
        self.panel.on_change({"action": "preview_banner", "online": True})
        original = self.mod._preview_popup
        self.panel.on_change({"action": "banner_style", "index": 1})
        styled = self.mod._preview_popup
        original.hide.assert_called_once()

        self.panel.on_change({"action": "capture"})
        self.panel.on_change({"action": "key", "code": 8})
        styled.hide.assert_called_once()
        call = self.mod.NotificationPlate.call_args
        self.assertTrue(call.args[1])
        self.assertEqual(call.kwargs["style"], "21")
        self.assertEqual(call.kwargs["shortcut"], "")
        self.assertEqual(self.mod._whisper_hotkey_label, "Ctrl+T")

    def test_banner_size_updates_previews_and_only_persists_on_apply(self):
        self.path.parent.mkdir()
        self.path.write_text(json.dumps({"banner_style": "31", "custom": True}))
        self.mod._load_settings()
        self.mod._on_settings_opened()
        self.panel = self.mod.ModsSettings(self.window)
        self.mod.NotificationPlate = Mock(side_effect=lambda *args, **kwargs: Mock(online=args[1]))
        for invalid in (-1, 3, 0.5, True, "2", None):
            self.panel.on_change({"action": "banner_size", "index": invalid})
            self.assertFalse(self.panel.dirty)

        self.panel.on_change({"action": "preview_banner", "online": True})
        original = self.mod._preview_popup
        inline = self.window.flashObject.as_setTankmateSettings.call_args.args[0]["bannerPreviews"]
        self.panel.on_change({"action": "banner_size", "index": 2})
        original.hide.assert_called_once()
        self.assertEqual(self.mod.NotificationPlate.call_args.kwargs["banner_size"], 115)
        data = self.window.flashObject.as_setTankmateSettings.call_args.args[0]
        self.assertEqual(data["bannerSizeLabels"][data["bannerSize"]], "115%")
        self.assertEqual(data["bannerPreviews"], inline)
        self.assertNotIn("banner_size", json.loads(self.path.read_text()))
        self.assertEqual(self.mod._banner_size, 100)
        self.panel.close()
        self.assertEqual(self.mod.ModsSettings(self.window).size, 100)

        self.panel = self.mod.ModsSettings(self.window)
        self.panel.on_change({"action": "banner_size", "index": 0.0})
        self.assertTrue(self.panel.apply())
        self.mod._load_settings()
        self.assertEqual(self.mod.ModsSettings(self.window).size, 85)
        saved = json.loads(self.path.read_text())
        self.assertEqual(saved["banner_style"], "31")
        self.assertTrue(saved["custom"])
        saved["banner_size"] = [85]
        self.path.write_text(json.dumps(saved))
        self.mod._load_settings()
        self.assertEqual(self.mod.ModsSettings(self.window).size, 100)

    def test_ukrainian_preview_supplies_the_same_localized_textures_as_the_hud(self):
        self.mod.getClientLanguage.return_value = "uk"
        self.panel.on_change({"action": "banner_style", "index": 6})
        online, offline = self.window.flashObject.as_setTankmateSettings.call_args.args[0]["bannerPreviews"]

        self.assertEqual([layer["path"].split("/")[-1] for layer in online["images"]],
                         ["plate-36-online.png", "text-uk-online-bold-9bc178.png", "text-uk-ready-bold-f1eadb.png"])
        self.assertEqual([layer["path"].split("/")[-1] for layer in offline["images"]],
                         ["plate-36-offline.png", "text-uk-offline-bold-ed735e.png"])

    def test_action_caption_keeps_a_gap_before_the_shortcut(self):
        self.mod.getClientLanguage.return_value = "uk"
        styles = self.mod._banner_styles()[0]
        online, _ = self.mod._banner_previews("21", styles["21"], "Ctrl+Alt+F9")
        action = next(layer for layer in online["images"][1:] if layer["role"] == "whisper")
        shortcut = next(label for label in online["labels"] if label["role"] == "whisperHotkey")
        self.assertIn("-bold-", action["path"])
        self.assertLessEqual(action["x"] + action["width"] + 7, shortcut["x"])

    def test_service_alert_aligns_the_status_ink_to_the_nickname(self):
        self.mod.getClientLanguage.return_value = "uk"
        design = self.mod._banner_styles()[0]["21"]
        for state in ("online", "offline", "passive"):
            with self.subTest(state=state):
                sample = self.mod._styled_banner_sample("21", state, design[state], "SteelFox", "[WOLF]", "Ctrl+T")
                status = next(layer for layer in sample["images"] if layer.get("role") == "friendStatus")
                name = next(label for label in sample["labels"] if label["role"] == "friendName")
                asset = status["path"].split("/")[-1][:-4]
                texture_width, _ = self.mod._banner_text_sizes[asset]
                self.assertAlmostEqual(status["x"] + status["width"] / texture_width, name["x"])

    def test_field_comms_status_text_centers_on_the_baked_indicator_dot(self):
        # Captions are cropped to their ink, so a descender ("мережі") and a
        # descender-free word ("Online") have different baselines in the texture.
        design = dict(self.mod._banner_styles()[0]["comms"]["online"])
        del design["action"]  # only the status caption is under test
        self.mod._banner_text_sizes = {"text-uk-online-a1ee78": [149, 37, 29],
                                       "text-en-online-a1ee78": [104, 29, 27]}
        for language in ("uk", "en"):
            with self.subTest(language=language):
                self.mod.getClientLanguage.return_value = language
                sample = self.mod._styled_banner_sample("comms", "online", design, "SteelFox", "", "Ctrl+T")
                status = next(layer for layer in sample["images"] if layer.get("role") == "friendStatus")
                width, height, baseline = self.mod._banner_text_sizes["text-%s-online-a1ee78" % language]
                cap_center = status["y"] + (baseline - self.mod._CAPTION_CAP_HEIGHT / 2.0) * status["height"] / height
                self.assertAlmostEqual(cap_center, design["statusCenterY"])

    def test_long_localized_caption_keeps_its_height_where_the_slot_allows(self):
        self.mod.getClientLanguage.return_value = "fi"
        design = self.mod._banner_styles()[0]["22"]["offline"]
        self.mod._banner_text_sizes = {"text-fi-offline-ed735e": [230, 28]}

        sample = self.mod._styled_banner_sample("22", "offline", design, "SteelFox", "[WOLF]", "")
        status = next(layer for layer in sample["images"] if layer.get("role") == "friendStatus")

        self.assertAlmostEqual(status["height"], design["statusInkHeight"])
        self.assertLessEqual(status["x"] + status["width"], design["size"][0])

    def test_selected_style_controls_new_notifications_after_apply(self):
        class Panel:
            def __init__(self, path):
                self.textureName = path
                self.addChild = Mock()

            @property
            def width(self):
                return self.size[0]

            @property
            def height(self):
                return self.size[1]

        simple = Mock(side_effect=Panel)
        simple.eMaterialFX = SimpleNamespace(BLEND=1)
        simple.eFilterType = SimpleNamespace(LINEAR=1)
        simple.eHAnchor = simple.eVAnchor = SimpleNamespace(LEFT=1, TOP=1)
        self.mod.GUI.Simple = simple
        self.mod.GUI.Text = Mock(side_effect=lambda text: SimpleNamespace(
            text=text, stringDimensions=lambda value: (8 * len(value), 16)))
        self.mod.GUI.screenResolution = Mock(return_value=(1920, 1080))
        self.panel.on_change({"action": "banner_style", "index": 7.0})
        self.assertTrue(self.panel.apply())

        popup = self.mod.NotificationPlate("Friend", False, 0)
        popup.move(self.mod._HANGAR_POSITION, 1)

        self.assertTrue(popup.backdrop.textureName.endswith("plate-37-offline.png"))
        self.assertEqual({call.args[1] for call in popup.backdrop.addChild.call_args_list},
                         {"friendName", "friendStatus"})
        self.assertEqual(popup.styled_layers["friendStatus"][0].filterType, simple.eFilterType.LINEAR)
        replay = self.mod.NotificationPlate("Friend", True, 0)
        self.assertTrue(replay.backdrop.textureName.endswith("plate-37-passive.png"))
        self.assertIsNone(replay.whisper_bounds)
        shortcut = "Ctrl+Alt+Shift+F12"
        preview = self.mod.NotificationPlate("Friend", True, 0, style="23", preview=True, shortcut=shortcut)
        hint = preview.captions["whisperHotkey"].component
        self.assertEqual(hint.text, shortcut.encode())
        self.assertGreater(hint.size[0], 0)
        self.assertLess(hint.size[0], 8 * len(shortcut))

        service_alert = self.mod.NotificationPlate("SteelFox", False, 0, clan_tag="WOLF", style="21")
        design = self.mod._banner_styles()[0]["21"]["offline"]
        sample = self.mod._styled_banner_sample("21", "offline", design, "SteelFox", "[WOLF]", "Ctrl+T")
        nickname = next(label for label in sample["labels"] if label["role"] == "friendName")
        tag = service_alert.captions["clanTag"]

        self.assertLess(tag.box["size"], nickname["size"])
        self.assertEqual(tag.box["size"], nickname["clanSize"])
        self.assertEqual(tag.box["bold"], nickname["clanBold"])

        for resolution, max_width in (((1920, 1080), 400), ((1440, 1080), 316.8)):
            with self.subTest(resolution=resolution):
                self.mod.GUI.screenResolution.return_value = resolution
                online = self.mod.NotificationPlate("Friend", True, 0, style="36", preview=True)
                offline = self.mod.NotificationPlate("Friend", False, 0, style="36", preview=True)
                self.assertAlmostEqual(online.width, max_width)
                self.assertEqual(offline.width, 264)
        self.mod.GUI.screenResolution.return_value = (1920, 1080)
        for style in ("classic", "36"):
            for online in (True, False):
                with self.subTest(style=style, online=online):
                    plates = [self.mod.NotificationPlate("Friend", online, 0, style=style,
                                                        banner_size=size, preview=True)
                              for size in (85, 100, 115)]
                    self.assertLess(plates[0].width, plates[1].width)
                    self.assertLess(plates[1].width, plates[2].width)
                    self.assertLess(plates[0].height, plates[2].height)

    def stub_hud(self):
        class Panel:
            def __init__(self, path):
                self.textureName = path
                self.addChild = Mock()

            @property
            def width(self):
                return self.size[0]

            @property
            def height(self):
                return self.size[1]

        simple = Mock(side_effect=Panel)
        simple.eMaterialFX = SimpleNamespace(BLEND=1)
        simple.eFilterType = SimpleNamespace(LINEAR=1)
        simple.eHAnchor = simple.eVAnchor = SimpleNamespace(LEFT=1, TOP=1)
        self.mod.GUI.Simple = simple
        self.mod.GUI.Text = Mock(side_effect=lambda text: SimpleNamespace(
            text=text, stringDimensions=lambda value: (8 * len(value), 16)))
        self.mod.GUI.screenResolution = Mock(return_value=(1920, 1080))

    def test_surface_styles_keep_every_slot_inside_the_banner_budget(self):
        styles = self.mod._banner_styles()[0]
        for style in ("contact", "notice", "feed", "announce"):
            for state in ("online", "offline", "passive"):
                with self.subTest(style=style, state=state):
                    design = styles[style][state]
                    width, height = design["size"]
                    self.assertLessEqual(width, 400)
                    self.assertEqual("action" in design, state == "online")
                    for key in ("name", "status", "action", "message", "hotkey"):
                        if key in design:
                            x, y, slot_width, slot_height = design[key]
                            self.assertGreaterEqual(min(x, y), 0)
                            self.assertLessEqual(x + slot_width, width)
                            self.assertLessEqual(y + slot_height, height)

    def test_hangar_notice_draws_client_art_behind_its_captions(self):
        self.stub_hud()
        self.mod.ResMgr.isFile = Mock(return_value=True)
        popup = self.mod.NotificationPlate("Friend", False, 0, style="notice")
        popup.move(self.mod._HANGAR_POSITION, 1)
        art, _, _ = popup.styled_layers["art"]
        self.assertEqual(art.textureName, "gui/maps/icons/library/BgClanQuestNotification-1.png")
        self.assertGreater(art.position[2], popup.styled_layers["friendStatus"][0].position[2])

        self.mod.ResMgr.isFile = Mock(return_value=False)
        plain = self.mod.NotificationPlate("Friend", False, 0, style="notice")
        self.assertNotIn("art", plain.styled_layers)

    def test_top_announcement_is_centred_and_drops_in_from_above(self):
        self.stub_hud()
        popup = self.mod.NotificationPlate("Friend", True, 0, clan_tag="WOLF", style="announce", preview=True)
        popup.move(self.mod._HANGAR_POSITION, 1)
        x, y, _ = popup.backdrop.position
        self.assertEqual((x, y), (round((1920 - popup.width) / 2.0), round(1080 * 0.27)))
        self.assertGreaterEqual(y, 282)  # clear of the battle friend announcement
        self.assertGreaterEqual(popup.whisper_bounds[0], x)
        self.assertLessEqual(popup.whisper_bounds[2], x + popup.width)
        name, tag = popup.captions["friendName"], popup.captions["clanTag"]
        left, right = name.component.position[0], tag.component.position[0] + tag.text_width
        self.assertAlmostEqual((left + right) / 2.0, 960, delta=3)

        popup.move(self.mod._HANGAR_POSITION, 1, stack_offset=90)
        self.assertEqual(popup.backdrop.position[1], round(1080 * 0.27 + 90))
        popup.move(self.mod._HANGAR_POSITION, 0)
        self.assertLessEqual(popup.backdrop.position[1] + popup.height, 0)

        self.mod.GUI.screenResolution.return_value = (1280, 720)
        small = self.mod.NotificationPlate("Friend", True, 0, style="announce", preview=True)
        small.move(self.mod._HANGAR_POSITION, 1)
        self.assertEqual(small.backdrop.position[1], 290)

    def test_clear_binding_is_staged_until_apply(self):
        self.panel.stage("")
        self.assertEqual(self.mod._whisper_hotkey_label, "Ctrl+T")
        self.assertTrue(self.panel.apply())
        self.assertIsNone(self.mod._whisper_hotkey)

    def test_flash_key_capture_keeps_modifiers_and_accepts_a_former_test_shortcut(self):
        self.panel.on_change({"action": "capture"})
        self.mod.BigWorld.isKeyDown = lambda key: key == self.mod.Keys.KEY_LCONTROL
        self.panel.on_change({"action": "key", "code": 120})
        self.assertEqual(self.panel.shortcut, "Ctrl+F9")
        self.assertFalse(self.panel.capturing)
        self.panel.on_change({"action": "capture"})
        self.mod.BigWorld.isKeyDown = lambda key: key in (self.mod.Keys.KEY_LALT, self.mod.Keys.KEY_LSHIFT)
        self.panel.on_change({"action": "key", "code": 84})
        self.assertEqual(self.panel.shortcut, "Alt+Shift+T")
        self.assertFalse(self.panel.capturing)

    def test_native_key_snapshot_refreshes_long_hotkey_before_apply_and_reloads_after_apply(self):
        self.mod._on_settings_opened()
        self.mod.NotificationPlate = Mock(side_effect=lambda *args, **kwargs: Mock(online=args[1]))
        self.mod.BigWorld.isKeyDown = Mock(return_value=False)
        self.panel.on_change({"action": "banner_style", "index": 1})
        self.panel.on_change({"action": "preview_banner", "online": True})
        self.panel.on_change({"action": "capture"})
        event = Mock(key=self.mod.Keys.KEY_F9)
        event.isMouseButton.return_value = False
        event.isKeyDown.return_value = True
        event.isRepeatedEvent.return_value = False
        event.isCtrlDown.return_value = True
        event.isAltDown.return_value = True
        event.isShiftDown.return_value = True
        unknown = Mock(key=self.mod.Keys.KEY_NONE, **{"isMouseButton.return_value": False,
                       "isKeyDown.return_value": True})
        self.assertTrue(self.mod._handle_key_event(unknown))
        self.assertTrue(self.panel.capturing)
        self.assertTrue(self.mod._handle_key_event(event))
        event.isKeyDown.return_value = False
        self.assertTrue(self.mod._handle_key_event(event))

        binding = "Ctrl+Alt+Shift+F9"
        payload = self.window.flashObject.as_setTankmateSettings.call_args.args[0]
        online, offline = payload["bannerPreviews"]
        self.assertIn(binding, [label["text"] for label in online["labels"]])
        self.assertNotIn(binding, [label["text"] for label in offline["labels"]])
        self.assertEqual(self.mod.NotificationPlate.call_args.kwargs["shortcut"], binding)
        self.assertFalse(self.path.exists())

        self.assertTrue(self.panel.apply())
        self.mod._set_whisper_hotkey("Ctrl+T")
        self.mod._load_settings()
        self.assertEqual(self.mod._whisper_hotkey_label, binding)

    def test_escape_cancels_capture_and_backspace_clears_binding(self):
        self.panel.on_change({"action": "capture"})
        self.panel.on_change({"action": "key", "code": 27})
        self.assertFalse(self.panel.capturing)
        self.assertFalse(self.panel.dirty)
        self.panel.on_change({"action": "capture"})
        self.panel.on_change({"action": "key", "code": 8})
        self.assertEqual(self.panel.shortcut, "")
        self.assertFalse(self.panel.capturing)

    def test_failed_replace_restores_config_and_preserves_active_values(self):
        self.path.parent.mkdir()
        original = '{"whisper_hotkey": "CTRL+T", "enabled": true}'
        self.path.write_text(original)
        rename = self.mod.os.rename

        def fail_new_file(source, destination):
            if str(source).endswith(".tmp"):
                raise OSError("replace failed")
            return rename(source, destination)

        self.panel.stage("ALT+T")
        self.panel.on_change({"action": "enabled", "value": False})
        self.panel.on_change({"action": "banner_style", "index": 1})
        with patch.object(self.mod.os, "rename", side_effect=fail_new_file):
            self.assertFalse(self.panel.apply())
        self.assertEqual(self.path.read_text(), original)
        self.assertEqual(self.mod._whisper_hotkey_label, "Ctrl+T")
        self.assertTrue(self.mod._enabled)
        self.assertEqual(self.mod._banner_style, "classic")
        self.assertTrue(self.panel.dirty)


class ModsSettingsHookTests(unittest.TestCase):
    def setUp(self):
        self.mod, _ = load_mod()
        self.cls = type("SettingsWindow", (), {
            "_populate": Mock(), "_dispose": Mock(), "_SettingsWindow__apply": Mock(return_value="applied"),
            "onSettingsChange": Mock()})
        self.view_settings = type("ViewSettings", (), {
            "getDAAPIObject": lambda value: {"alias": value.alias, "url": "settingsWindow.swf"}})
        self.registry = SettingsRegistry(self.cls, self.view_settings, dict)
        self.registry.register('battle.0-tankmate-settings', 'tankmateSettings.swf', self.mod._make_settings_panel)
        self.window = self.cls()
        self.window.flashObject = Mock()

    @property
    def panel(self):
        return self.registry._windows[self.window]['battle.0-tankmate-settings']

    def test_only_settings_view_uses_bundled_ui_and_cleanup_restores_loader(self):
        settings = self.view_settings()
        settings.alias = "settingsWindow"
        other = self.view_settings()
        other.alias = "simpleDialog"
        self.assertEqual(settings.getDAAPIObject()["url"], "tankmateSettings.swf")
        self.assertEqual(other.getDAAPIObject()["url"], "settingsWindow.swf")
        self.registry.unregister("battle.0-tankmate-settings")
        self.assertEqual(settings.getDAAPIObject()["url"], "settingsWindow.swf")

    def test_cancel_discards_pending_mod_settings(self):
        self.mod._set_whisper_hotkey("CTRL+T")
        self.window._populate()
        self.assertTrue(self.mod._settings_open)
        self.panel.stage("ALT+T")
        self.panel.on_change({"action": "enabled", "value": False})
        self.panel.on_change({"action": "banner_style", "index": 1})
        self.assertTrue(self.panel.dirty)
        self.window._dispose()
        self.assertFalse(self.mod._settings_open)
        self.assertNotIn(self.window, self.registry._windows)
        self.assertEqual(self.mod._whisper_hotkey_label, "Ctrl+T")
        self.assertTrue(self.mod._enabled)
        self.assertEqual(self.mod._banner_style, "classic")

    def test_mod_callbacks_do_not_preview_stock_settings(self):
        self.window._populate()
        original = self.registry._hooks["onSettingsChange"][0]
        self.window.onSettingsChange("battle.0-tankmate-settings", {"action": "enabled", "value": False})
        original.assert_not_called()
        self.window.onSettingsChange("keyboard", {"forward": 87})
        original.assert_called_once_with(self.window, "keyboard", {"forward": 87})

    def test_failed_mod_save_still_applies_native_settings(self):
        self.window._populate()
        original = self.registry._hooks["_SettingsWindow__apply"][0]
        with patch.object(self.panel, "apply", return_value=False):
            result = self.window._SettingsWindow__apply({"native_setting": True}, False, True)
        original.assert_called_once_with(self.window, {"native_setting": True}, False, True)
        self.assertEqual(result, "applied")


if __name__ == "__main__":
    unittest.main()
