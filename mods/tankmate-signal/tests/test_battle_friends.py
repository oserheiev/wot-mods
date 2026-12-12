import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock


SOURCE = Path(__file__).resolve().parents[1] / "src" / "python" / "tankmate_battle_friends.py"
SPEC = importlib.util.spec_from_file_location("tankmate_battle_friends", SOURCE)
friends = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(friends)


def vehicle(vehicle_id, account, team):
    return SimpleNamespace(vehicleID=vehicle_id, player=SimpleNamespace(accountDBID=account), team=team)


class BattleFriendTests(unittest.TestCase):
    def test_replay_sample_excludes_player_and_platoon_and_is_stable(self):
        vehicles = [vehicle(i, 100 + i, 1 if i < 20 else 2) for i in range(10, 25)]
        arena = SimpleNamespace(
            getVehiclesInfoIterator=lambda: iter(reversed(vehicles)),
            isSquadMan={11, 12}.__contains__,
            isAllyTeam=lambda team: team == 1,
        )
        self.assertEqual(friends.replay_sample_colors(arena, 10), {
            13: friends.ALLY, 14: friends.ALLY, 15: friends.ALLY,
            20: friends.ENEMY, 21: friends.ENEMY, 22: friends.ENEMY,
        })

    def test_account_identity_both_teams_and_dynamic_platoons(self):
        vehicles = [
            vehicle(11, 900, 1),
            vehicle(12, 901, 1),
            vehicle(13, 902, 2),
            vehicle(14, 903, 1),
            vehicle(15, 0, 2),
            vehicle(16, 999, 2),
        ]
        squad = {11, 14}
        arena = SimpleNamespace(
            getVehiclesInfoIterator=lambda: iter(vehicles),
            isSquadMan=squad.__contains__,
            isAllyTeam=lambda team: team == 1,
        )
        contacts = {0, 900, 901, 902, 903}
        self.assertEqual(friends.friend_colors(arena, contacts, 900), {12: friends.ALLY, 13: friends.ENEMY})
        squad.add(12)
        squad.remove(14)
        self.assertEqual(friends.friend_colors(arena, contacts, 900), {13: friends.ENEMY, 14: friends.ALLY})

    def test_stays_visible_during_countdown_after_the_minimum(self):
        notice = friends.Announcement()
        self.assertTrue(notice.wants_display(5, countdown=True, eligible=True, accessible=True))
        notice.shown(5)
        self.assertTrue(notice.wants_display(25, countdown=True, eligible=True, accessible=True))
        self.assertFalse(notice.wants_display(35, countdown=False, eligible=True, accessible=True))

    def test_short_countdown_and_hidden_hud_only_count_visible_time(self):
        notice = friends.Announcement()
        self.assertTrue(notice.wants_display(25, countdown=True, eligible=True, accessible=True))
        notice.shown(25)
        self.assertFalse(notice.wants_display(28, countdown=True, eligible=True, accessible=False))
        self.assertTrue(notice.wants_display(45, countdown=False, eligible=True, accessible=True))
        notice.shown(45)
        self.assertTrue(notice.wants_display(51.9, countdown=False, eligible=True, accessible=True))
        self.assertFalse(notice.wants_display(52, countdown=False, eligible=True, accessible=True))

    def test_countdown_hidden_from_the_start_can_announce_on_return(self):
        notice = friends.Announcement()
        self.assertFalse(notice.wants_display(15, countdown=True, eligible=True, accessible=False))
        self.assertTrue(notice.wants_display(45, countdown=False, eligible=True, accessible=True))
        notice.shown(45)
        self.assertTrue(notice.wants_display(54.9, countdown=False, eligible=True, accessible=True))
        self.assertFalse(notice.wants_display(55, countdown=False, eligible=True, accessible=True))

    def test_friend_first_eligible_during_play_does_not_create_new_announcement(self):
        notice = friends.Announcement()
        self.assertFalse(notice.wants_display(15, countdown=True, eligible=False, accessible=True))
        self.assertFalse(notice.wants_display(45, countdown=False, eligible=True, accessible=True))

    def test_friend_outline_uses_stock_team_slots_and_restores_them_as_aim_moves(self):
        battle = friends.BattleFriends.__new__(friends.BattleFriends)
        stock = Mock()
        battle.edge_controller = SimpleNamespace(g_instance=stock)
        battle.world = Mock()
        battle.options = lambda: {"battle_vehicle_highlight": True}
        battle.eligible = {12: friends.ALLY, 13: friends.ENEMY}
        battle.edge_tint = None
        ally_tint, enemy_tint = object(), object()
        battle.outline_colors = {friends.ALLY: (2, ally_tint), friends.ENEMY: (1, enemy_tint)}

        battle.update_edge(SimpleNamespace(id=12))
        battle.world.wgSetEdgeDetectEdgeColor.assert_called_once_with(2, ally_tint)
        battle.update_edge(SimpleNamespace(id=13))
        stock.updateColors.assert_called_once_with()
        battle.world.wgSetEdgeDetectEdgeColor.assert_called_with(1, enemy_tint)
        battle.update_edge(SimpleNamespace(id=16))
        self.assertEqual(stock.updateColors.call_count, 2)
        self.assertIsNone(battle.edge_tint)

    def test_marker_movie_is_used_only_over_the_stock_movie(self):
        metadata = json.dumps({"base_swf_sha256": hashlib.sha256(b"stock").hexdigest()})

        def switched(stock, current="battleVehicleMarkersApp.swf"):
            sections = {friends.MARKERS_METADATA: SimpleNamespace(asBinary=metadata.encode())}
            if stock is not None:
                sections[friends.MARKERS_PATH] = SimpleNamespace(asBinary=stock)
            manager = SimpleNamespace(MARKERS_MANAGER_SWF=current)
            result = friends.use_marker_movie(manager, SimpleNamespace(openSection=sections.get))
            return result, manager.MARKERS_MANAGER_SWF

        self.assertEqual(switched(b"stock"), (True, "tankmateVehicleMarkers.swf"))
        self.assertEqual(switched(b"another mod"), (False, "battleVehicleMarkersApp.swf"))
        self.assertEqual(switched(None), (False, "battleVehicleMarkersApp.swf"))
        self.assertEqual(switched(b"stock", "other.swf"), (False, "other.swf"))

    def test_markers_of_another_movie_are_not_called(self):
        battle = friends.BattleFriends.__new__(friends.BattleFriends)
        battle.plugin = Mock()
        battle.marker_colors = {}
        battle.marker_movie = False

        battle.update_markers({12: friends.ALLY})

        battle.plugin.invokeMarker.assert_not_called()

    def test_team_lists_stay_untouched_with_xvm(self):
        battle = friends.BattleFriends.__new__(friends.BattleFriends)
        battle.panel = Mock()
        battle.errors = set()
        battle.xvm = lambda: True

        battle.tint_team_lists({"12": friends.ALLY})
        battle.panel.listLeft.tintTankmateFriends.assert_not_called()

        battle.xvm = lambda: False
        battle.tint_team_lists({"12": friends.ALLY})
        battle.panel.listLeft.tintTankmateFriends.assert_called_once_with({"12": friends.ALLY})
        battle.panel.listRight.tintTankmateFriends.assert_called_once_with({"12": friends.ALLY})
