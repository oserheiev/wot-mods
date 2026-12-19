import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src/python'
sys.path.insert(0, str(SOURCE))

import frontline_client
import frontline_model
import frontline_style


class FrontlineEnabledTests(unittest.TestCase):
    def setUp(self):
        working = tempfile.TemporaryDirectory()
        self.addCleanup(working.cleanup)
        self.path = Path(working.name) / 'frontline.json'
        self.config = str(self.path)
        self.labels = json.loads((ROOT / 'src/translations/frontline-labels.json').read_text(encoding='utf-8'))
        self.window = SimpleNamespace(flashObject=SimpleNamespace(as_setFrontlineSettings=self.save_payload))

    def save_payload(self, payload):
        self.payload = payload

    def load_panel(self, applied):
        with patch.dict(sys.modules, {
            'gui.mods.frontline_client': frontline_client,
            'gui.mods.frontline_labels': SimpleNamespace(get_labels=lambda: self.labels['uk']),
        }):
            module = runpy.run_path(str(SOURCE / 'frontline_settings.py'))
        return module['FrontlineSettings'](self.window, self.config, applied)

    def test_checkbox_stages_persistent_state_until_apply(self):
        applied = []
        panel = self.load_panel(applied.append)
        panel.sync_ui()
        self.assertTrue(self.payload['enabled'])
        self.assertEqual(self.payload['settingsLink'], 'battle.1-frontline-settings')
        self.assertEqual(self.payload['enabledLabel'], self.labels['uk']['enabledLabel'])

        panel.on_change({'action': 'enabled', 'value': False})
        self.assertTrue(self.payload['dirty'])
        self.assertFalse(self.payload['enabled'])
        self.assertTrue(frontline_client.read_settings(self.config).enabled)

        panel.apply()
        self.assertFalse(self.payload['dirty'])
        self.assertFalse(frontline_client.read_settings(self.config).enabled)
        self.assertEqual([value.enabled for value in applied], [False])

    def test_cancel_leaves_the_saved_enabled_value(self):
        panel = self.load_panel(lambda _: self.fail('Cancel applied a pending value'))
        panel.on_change({'action': 'enabled', 'value': False})
        panel.close()

        self.load_panel(None).sync_ui()
        self.assertTrue(self.payload['enabled'])

    def load_mod(self):
        class MinimapComponent:
            def _populate(self):
                pass

            def _dispose(self):
                pass

        modules = {
            'BattleReplay': SimpleNamespace(g_replayCtrl=None),
            'BigWorld': SimpleNamespace(callback=self.schedule, cancelCallback=self.cancel, entity=lambda _: None),
            'Math': SimpleNamespace(Matrix=lambda matrix: SimpleNamespace(translation=matrix)),
            'constants': SimpleNamespace(ARENA_BONUS_TYPE=SimpleNamespace(REGULAR=1),
                                         ARENA_PERIOD=SimpleNamespace(BATTLE=3, AFTERBATTLE=4)),
            'gui.Scaleform.daapi.view.battle.classic.minimap': SimpleNamespace(ClassicMinimapComponent=MinimapComponent),
            'gui.battle_control.battle_constants': SimpleNamespace(
                VEHICLE_LOCATION=SimpleNamespace(AOI=1, FAR=2, AOI_TO_FAR=3)),
            'gui.mods.frontline_client': frontline_client,
            'gui.mods.frontline_model': frontline_model,
            'gui.mods.frontline_style': frontline_style,
        }
        with patch.dict(sys.modules, modules):
            mod = runpy.run_path(str(SOURCE / 'mod_frontline.py'))
        mod['init'].__globals__['_CONFIG'] = self.config
        return mod

    def schedule(self, _, callback):
        self.callback = callback
        return 1

    def cancel(self, _):
        self.callback = None

    def battle_view(self, draws, visibility):
        roster = [SimpleNamespace(team=team, vehicleID=team * 100 + index, isAlive=lambda: True)
                  for team in (1, 2) for index in range(15)]
        def entry(position):
            return SimpleNamespace(isActive=lambda: True, getLocation=lambda: 1, getMatrix=lambda: position)

        entries = {100: entry((100, 0, 100)), 200: entry((900, 0, 900))}
        visitor = SimpleNamespace(getArenaBonusType=lambda: 1, getArenaPeriod=lambda: 3)
        data = SimpleNamespace(getVehiclesInfoIterator=lambda: iter(roster), getNumberOfTeam=lambda: 1,
                               getAttachedVehicleID=lambda: None, getPlayerVehicleID=lambda: None)
        return TestableView(
            sessionProvider=SimpleNamespace(arenaVisitor=visitor, getArenaDP=lambda: data),
            flashObject=SimpleNamespace(as_setFrontlineEnabled=visibility.append,
                                       as_drawFrontline=lambda lines, fills: draws.append((lines, fills))),
            _isDAAPIInited=lambda: True, getPlugin=lambda _: SimpleNamespace(_entries=entries),
            getBoundingBox=lambda: ((0, 0), (1000, 1000)))

    def test_applying_disabled_clears_an_existing_line_and_reenable_redraws(self):
        mod = self.load_mod()
        self.callback = None
        mod['_ORIGINALS']['_populate'] = lambda _: None
        draws, visibility = [], []
        view = self.battle_view(draws, visibility)

        mod['_populate'](view)
        self.callback()
        self.assertTrue(draws[-1][0])
        self.assertTrue(visibility[-1])

        mod['_apply_preferences'](frontline_client.Settings(50, False))
        self.assertFalse(visibility[-1])
        self.assertIsNone(self.callback)

        mod['_apply_preferences'](frontline_client.Settings(50, True))
        self.callback()
        self.assertEqual(visibility, [True, False, True])
        self.assertEqual(len(draws), 2)
        self.assertTrue(draws[-1][0])

    def test_saved_disabled_state_keeps_settings_registered_and_skips_automatic_welcome(self):
        self.path.write_text('{"enabled":false}', encoding='utf-8')
        mod = self.load_mod()
        self.callback = None
        registrations = {}
        welcome = {}
        native_ui = SimpleNamespace(
            settings=SimpleNamespace(register=lambda key, movie, panel: registrations.update({key: movie})),
            welcomes=SimpleNamespace(register=lambda key, priority, movie, due, *args: welcome.update({key: due})))
        with patch.dict(sys.modules, {
            'gui.mods.frontline_mod_ui': SimpleNamespace(owner=lambda: native_ui),
            'gui.mods.frontline_settings': SimpleNamespace(FrontlineSettings=object,
                                                          SETTINGS_LINK='battle.1-frontline-settings'),
            'gui.mods.frontline_welcome': SimpleNamespace(build_payload=lambda: {}),
        }):
            mod['init']()

        draws, visibility = [], []
        mod['_populate'](self.battle_view(draws, visibility))
        self.assertIsNone(self.callback)
        self.assertEqual(registrations, {'battle.1-frontline-settings': 'frontlineSettings.swf'})
        self.assertTrue(welcome['frontline']())
        self.assertFalse(frontline_client.welcome_acknowledged(self.config))


class TestableView(SimpleNamespace):
    __hash__ = object.__hash__
