"""Identify friends in the live battle roster and time the countdown announcement."""

import hashlib
import json

ALLY = 0x42E8D0
ENEMY = 0xFF69AB
MINIMUM_VISIBLE = 10.0
RANDOM_RULES = ('ctf', 'domination', 'assault')

STOCK_MARKERS = 'battleVehicleMarkersApp.swf'
TANKMATE_MARKERS = 'tankmateVehicleMarkers.swf'
MARKERS_PATH = 'gui/flash/' + STOCK_MARKERS
MARKERS_METADATA = 'gui/maps/icons/tankmate_signal/battle-vehicle-markers.build.json'


def use_marker_movie(manager, resources):
    """Load our marker movie only where the client would have loaded the stock one.

    A package may not ship a movie under another mod's path, so ours has its own name. XVM and other
    marker mods replace the stock path, and then their movie has to stay.
    """
    if manager.MARKERS_MANAGER_SWF != STOCK_MARKERS:
        return False
    movie = resources.openSection(MARKERS_PATH)
    metadata = resources.openSection(MARKERS_METADATA)
    if movie is None or metadata is None:
        return False
    if hashlib.sha256(movie.asBinary).hexdigest() != json.loads(metadata.asBinary)['base_swf_sha256']:
        return False
    manager.MARKERS_MANAGER_SWF = TANKMATE_MARKERS
    return True


def friend_colors(arena, friend_ids, own_account):
    """Use account IDs and the same platoon test the stock HUD uses."""
    colors = {}
    if not friend_ids or not own_account:
        return colors
    for vehicle in arena.getVehiclesInfoIterator():
        account = vehicle.player.accountDBID
        if not account or account == own_account or account not in friend_ids:
            continue
        if not arena.isSquadMan(vehicle.vehicleID):
            colors[vehicle.vehicleID] = ALLY if arena.isAllyTeam(vehicle.team) else ENEMY
    return colors


def replay_sample_colors(arena, player_vehicle_id):
    """Pick a few roster entries on both sides for an explicitly enabled replay demo."""
    vehicles = sorted(arena.getVehiclesInfoIterator(), key=lambda vehicle: vehicle.vehicleID)
    colors = {}
    for ally, color in ((True, ALLY), (False, ENEMY)):
        candidates = [vehicle.vehicleID for vehicle in vehicles
                      if vehicle.vehicleID != player_vehicle_id
                      and arena.isAllyTeam(vehicle.team) == ally
                      and not arena.isSquadMan(vehicle.vehicleID)]
        colors.update((vehicle_id, color) for vehicle_id in candidates[:3])
    return colors


class Announcement(object):
    def __init__(self):
        self.pending = False
        self.remaining = MINIMUM_VISIBLE
        self.visible_since = None

    def pause(self, now):
        if self.visible_since is not None:
            self.remaining = max(0.0, self.remaining - max(0.0, now - self.visible_since))
            self.visible_since = None

    def wants_display(self, now, countdown, eligible, accessible):
        if countdown and eligible:
            self.pending = True
        if not accessible or not eligible:
            self.pause(now)
            return False
        if countdown:
            return True
        if not self.pending:
            return False
        visible = 0.0 if self.visible_since is None else now - self.visible_since
        return self.remaining > visible

    def shown(self, now):
        if self.visible_since is None:
            self.visible_since = now


class BattleFriends(object):
    def __init__(self, clock, friends, own_account, strings, options, log, xvm):
        import BigWorld
        import Math
        import ResMgr
        import Windowing
        from Avatar import PlayerAvatar
        from constants import ARENA_BONUS_TYPE, ARENA_GUI_TYPE, ARENA_PERIOD
        from gui.Scaleform.daapi.view.battle.classic.page import ClassicPage
        from gui.Scaleform.daapi.view.battle.shared.markers2d.manager import MarkersManager
        from gui.Scaleform.daapi.view.battle.shared.markers2d.vehicle_plugins import VehicleMarkerPlugin
        from helpers import EdgeDetectColorController

        self.clock, self.friends, self.own_account = clock, friends, own_account
        self.strings, self.options, self.log = strings, options, log
        self.xvm = xvm
        self.markers_manager = MarkersManager
        self.windowing, self.world = Windowing, BigWorld
        self.edge_controller = EdgeDetectColorController
        # Native Highlighter uses slot 1 for enemies and slot 2 for allies.
        self.outline_colors = {
            ALLY: (2, Math.Vector4(66 / 255.0, 232 / 255.0, 208 / 255.0, 1.0)),
            ENEMY: (1, Math.Vector4(1.0, 105 / 255.0, 171 / 255.0, 1.0)),
        }
        self.random_gui, self.random_bonus = ARENA_GUI_TYPE.RANDOM, ARENA_BONUS_TYPE.REGULAR
        self.waiting = ARENA_PERIOD.WAITING
        self.countdown = ARENA_PERIOD.PREBATTLE
        self.battle_period = ARENA_PERIOD.BATTLE
        self.plugin = None
        self.marker_colors = {}
        self.eligible = {}
        self.view = None
        self.page = None
        self.timer = Announcement()
        self.edge_tint = None
        self.flash = None
        self.panel = None
        self.hooks = []
        self.errors = set()
        self.marker_movie = self.safe('marker movie', use_marker_movie, MarkersManager, ResMgr)
        log('vehicle marker colors %s' % ('enabled' if self.marker_movie
                                          else 'disabled: the stock marker movie is replaced or unreadable'))
        self.hook(ClassicPage, '_populate', self.page_populate)
        self.hook(ClassicPage, '_dispose', self.page_dispose)
        self.hook(VehicleMarkerPlugin, 'start', self.marker_start)
        self.hook(VehicleMarkerPlugin, 'stop', self.marker_stop)
        self.hook(PlayerAvatar, 'targetFocus', self.target_focus)
        self.hook(PlayerAvatar, 'targetBlur', self.target_blur)
        Windowing.addWindowAccessibilitynHandler(self.accessibility_changed)

    def page_populate(self, original, view):
        result = original(view)
        self.view = view
        return result

    def page_dispose(self, original, view):
        if self.view is view:
            self.view = None
            self.clear()
        return original(view)

    def hook(self, cls, name, handler):
        original = getattr(cls, name)
        owned = name in cls.__dict__

        def patched(obj, *args, **kwargs):
            return handler(original, obj, *args, **kwargs)

        setattr(cls, name, patched)
        self.hooks.append((cls, name, patched, original, owned))

    def marker_start(self, original, plugin, *args, **kwargs):
        result = original(plugin, *args, **kwargs)
        self.plugin = plugin
        self.marker_colors.clear()
        return result

    def marker_stop(self, original, plugin, *args, **kwargs):
        if self.plugin is plugin:
            self.plugin = None
            self.marker_colors.clear()
        return original(plugin, *args, **kwargs)

    def target_focus(self, original, avatar, target):
        self.safe('vehicle outline', self.update_edge, target)
        return original(avatar, target)

    def target_blur(self, original, avatar, previous):
        try:
            return original(avatar, previous)
        finally:
            self.safe('vehicle outline', self.update_edge, None)

    def update_edge(self, target):
        controller = self.edge_controller.g_instance
        if controller is None:
            return
        color = self.eligible.get(getattr(target, 'id', None)) if self.options()['battle_vehicle_highlight'] else None
        if self.edge_tint is not None and color != self.edge_tint:
            controller.updateColors()
            self.edge_tint = None
        if color is not None:
            slot, tint = self.outline_colors[color]
            self.world.wgSetEdgeDetectEdgeColor(slot, tint)
            self.edge_tint = color

    def safe(self, name, operation, *args):
        try:
            return operation(*args)
        except Exception as error:
            if name not in self.errors:
                self.errors.add(name)
                self.log('could not update battle friends %s: %s' % (name, error))
            return None

    def accessibility_changed(self, accessible):
        if not accessible:
            self.timer.pause(self.clock())
            if self.flash is not None:
                self.safe('announcement', self.call_flash, 'as_updateTankmateFriendNotice', '')

    def call_flash(self, method, *args):
        return getattr(self.flash, method)(*args)

    def update_markers(self, colors):
        if self.plugin is None or not self.marker_movie:
            return
        previous = self.marker_colors
        current = {}
        for vehicle_id in set(previous).union(colors):
            marker_id = self.plugin.getVehicleMarkerID(vehicle_id)
            if marker_id is None:
                continue
            color = colors.get(vehicle_id, -1)
            state = marker_id, color
            if state != previous.get(vehicle_id):
                self.plugin.invokeMarker(marker_id, 'setTankmateFriendColor', color)
            if color >= 0:
                current[vehicle_id] = state
        self.marker_colors = current

    def clear(self):
        self.eligible = {}
        self.safe('vehicle outline', self.update_edge, None)
        self.safe('vehicle markers', self.update_markers, {})
        self.tint_team_lists(None)
        if self.flash is not None:
            self.safe('minimap', self.call_flash, 'as_tintTankmateMinimap', None)
            self.safe('announcement', self.call_flash, 'as_updateTankmateFriendNotice', '')
        self.panel = self.flash = self.page = None
        self.timer = Announcement()

    def close(self):
        self.view = None
        self.clear()
        self.windowing.removeWindowAccessibilityHandler(self.accessibility_changed)
        if self.marker_movie and self.markers_manager.MARKERS_MANAGER_SWF == TANKMATE_MARKERS:
            self.markers_manager.MARKERS_MANAGER_SWF = STOCK_MARKERS
        for cls, name, patched, original, owned in reversed(self.hooks):
            current = getattr(cls, name)
            if getattr(current, 'im_func', current) is patched:
                if owned:
                    setattr(cls, name, getattr(original, 'im_func', original))
                else:
                    delattr(cls, name)
        self.hooks = []

    @staticmethod
    def flash_of(view, alias):
        component = view.getComponent(alias)
        return component.flashObject if component is not None and component._isDAAPIInited() else None

    def tint_team_lists(self, colors):
        # XVM draws its own team lists.
        if self.panel is not None and not self.xvm():
            self.safe('team lists', self.update_roster, colors)

    def update_roster(self, colors):
        for side in (self.panel.listLeft, self.panel.listRight):
            if side is not None:
                side.tintTankmateFriends(colors)

    def update(self, view, enabled, replay, settings_open):
        if view is not self.page:
            self.clear()
            self.page = view
        if view is None or not view._isDAAPIInited():
            return
        visitor = view.sessionProvider.arenaVisitor
        arena_type = visitor.getArenaType() if visitor is not None else None
        if (arena_type is None or visitor.getArenaGuiType() != self.random_gui
                or visitor.getArenaBonusType() != self.random_bonus or arena_type.gameplayName not in RANDOM_RULES):
            return
        period = replay.getArenaPeriod() if replay is not None else visitor.getArenaPeriod()
        if period not in (self.waiting, self.countdown, self.battle_period):
            if self.flash is not None or self.eligible:
                self.clear()
            return
        arena = view.sessionProvider.getArenaDP()
        self.eligible = self.get_colors(arena, enabled, replay)
        options = self.options()
        self.safe('vehicle outline', self.update_edge, getattr(self.world.player(), 'target', None))
        marker_colors = self.eligible if options['battle_vehicle_highlight'] else {}
        self.safe('vehicle markers', self.update_markers, marker_colors)
        self.panel = self.flash_of(view, 'playersPanel')
        self.tint_team_lists(self.flash_colors(self.eligible)
                             if options['roster_highlight'] and self.eligible else None)
        self.flash = self.flash_of(view, 'battleMessenger')
        if self.flash is not None:
            self.safe('minimap', self.call_flash, 'as_tintTankmateMinimap',
                      self.flash_colors(marker_colors) if marker_colors else None)
        self.update_notice(view, period, settings_open, options)

    def get_colors(self, arena, enabled, replay):
        if not enabled or arena is None:
            return {}
        if replay is None:
            return friend_colors(arena, self.friends(), self.own_account())
        player = self.world.player()
        return replay_sample_colors(arena, player.playerVehicleID) if player is not None else {}

    @staticmethod
    def flash_colors(colors):
        return {str(vehicle_id): color for vehicle_id, color in colors.items()}

    def update_notice(self, view, period, settings_open, options):
        now = self.clock()
        countdown = period == self.countdown
        accessible = (self.flash is not None and not settings_open and view._isDAAPIInited()
                      and not view._isBattleLoading and view.isGuiVisible()
                      and self.world.isWindowVisible() and self.windowing.isWindowAccessible())
        eligible = options['battle_announcement'] and bool(self.eligible)
        show = self.timer.wants_display(now, countdown, eligible, accessible)
        if self.flash is None:
            return
        strings = self.strings() if show else {}
        message = strings.get('one' if len(self.eligible) == 1 else 'many', '')
        if self.safe('announcement', self.call_flash, 'as_updateTankmateFriendNotice', message):
            self.timer.shown(now)
        else:
            self.timer.pause(now)
