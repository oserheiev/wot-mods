import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src' / 'python'))

from frontline_client import Settings, create_payload, read_positions, read_settings, write_settings


class ClientDataTests(unittest.TestCase):
    def test_imports_without_the_ctypes_extension(self):
        source = Path(__file__).resolve().parents[1] / 'src' / 'python' / 'frontline_client.py'
        with patch.dict(sys.modules, {'ctypes': None}):
            runpy.run_path(str(source))

    def test_reads_only_live_native_markers_and_the_player(self):
        vehicles = [
            SimpleNamespace(vehicleID=1, team=1, isAlive=lambda: True),
            SimpleNamespace(vehicleID=2, team=1, isAlive=lambda: True),
            SimpleNamespace(vehicleID=3, team=2, isAlive=lambda: True),
            SimpleNamespace(vehicleID=4, team=2, isAlive=lambda: True),
            SimpleNamespace(vehicleID=5, team=2, isAlive=lambda: False),
        ]
        entries = {
            2: SimpleNamespace(isActive=lambda: True, getLocation=lambda: 2, getMatrix=lambda: (300, 400)),
            3: SimpleNamespace(isActive=lambda: True, getLocation=lambda: 0, getMatrix=lambda: (800, 900)),
            4: SimpleNamespace(isActive=lambda: True, getLocation=lambda: 1, getMatrix=lambda: (550, 650)),
            5: SimpleNamespace(isActive=lambda: True, getLocation=lambda: 1, getMatrix=lambda: (900, 900)),
        }
        allies, spotted, living = read_positions(vehicles, entries, 1, 1, (100, 200), (1, 2, 3), tuple)
        self.assertEqual(allies, {1: (100, 200), 2: (300, 400)})
        self.assertEqual(spotted, {4: (550, 650)})
        self.assertEqual(living, {3, 4})

    def test_spectated_ally_uses_the_personal_marker_without_a_regular_entry(self):
        vehicles = [
            SimpleNamespace(vehicleID=1, team=1, isAlive=lambda: False),
            SimpleNamespace(vehicleID=2, team=1, isAlive=lambda: True),
            SimpleNamespace(vehicleID=3, team=2, isAlive=lambda: True),
        ]
        allies, spotted, living = read_positions(vehicles, {}, 1, 2, (150, 200), (1, 2, 3), tuple)
        self.assertEqual(allies, {2: (150, 200)})
        self.assertEqual(spotted, {})
        self.assertEqual(living, {3})

    def test_an_enemy_followed_by_a_replay_camera_does_not_create_a_contact(self):
        vehicle = SimpleNamespace(vehicleID=3, team=2, isAlive=lambda: True)
        allies, spotted, living = read_positions([vehicle], {}, 1, 3, (150, 200), (1, 2, 3), tuple)
        self.assertEqual((allies, spotted, living), ({}, {}, {3}))

    def test_projects_data_to_the_minimap_with_north_at_the_top(self):
        line = (('outline', (-100, 400), (400, -100)),)
        regions = (('ally', ((-100, 400), (400, 400), (400, -100))),)
        self.assertEqual(create_payload(((-100, -100), (400, 400)), line, regions),
                         ([['outline', [0, 0], [1, 1]]], [['ally', [0, 0], [1, 0], [1, 1]]]))

    def test_preset_persists_without_removing_other_values(self):
        with tempfile.TemporaryDirectory() as working:
            path = Path(working) / 'frontline.json'
            path.write_text('{"other": true}', encoding='utf-8')
            self.assertEqual(read_settings(str(path)), Settings(50, True))
            self.assertTrue(write_settings(str(path), Settings(150, False)))
            self.assertEqual(read_settings(str(path)), Settings(150, False))
            self.assertFalse(write_settings(str(path), Settings(60, True)))
            self.assertEqual(json.loads(path.read_text(encoding='utf-8')),
                             {'other': True, 'check_distance': 150, 'enabled': False})

    def test_existing_distance_config_defaults_distance(self):
        with tempfile.TemporaryDirectory() as working:
            path = Path(working) / 'frontline.json'
            path.write_text('{"check_distance": 100}', encoding='utf-8')
            self.assertEqual(read_settings(str(path)), Settings(100, True))


    def test_only_a_false_boolean_disables_legacy_configuration(self):
        with tempfile.TemporaryDirectory() as working:
            path = Path(working) / 'frontline.json'
            for value in (None, '', 'false', 0):
                with self.subTest(value=value):
                    path.write_text(json.dumps({'enabled': value}), encoding='utf-8')
                    self.assertTrue(read_settings(str(path)).enabled)
