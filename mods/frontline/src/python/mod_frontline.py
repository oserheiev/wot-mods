"""World of Tanks entry point for the Frontline minimap overlay."""

import logging
import os
from collections import Counter

import BattleReplay
import BigWorld
import Math
from constants import ARENA_BONUS_TYPE, ARENA_PERIOD
from gui.Scaleform.daapi.view.battle.classic.minimap import ClassicMinimapComponent
from gui.battle_control.battle_constants import VEHICLE_LOCATION
from gui.mods.frontline_client import (acknowledge_welcome, create_payload,
                                       read_positions, read_settings, welcome_acknowledged, world_position)
from gui.mods.frontline_model import Frontline
from gui.mods.frontline_style import smooth_paths


_LOG = logging.getLogger('Frontline')
_CONFIG = os.path.join('mods', 'configs', 'frontline.json')
_ACTIVE = {}
_ORIGINALS = {}
_ui = None
_LIVE_LOCATIONS = (VEHICLE_LOCATION.AOI, VEHICLE_LOCATION.FAR, VEHICLE_LOCATION.AOI_TO_FAR)


def _matrix_position(matrix):
    return world_position(Math.Matrix(matrix).translation)


class Overlay(object):
    def __init__(self, view):
        self.view = view
        self.callback = None
        self.settings = read_settings(_CONFIG)
        self.model = None
        self.last_frame = None
        self.replay_time = None
        self.ready = False

    def schedule(self):
        if self.settings.enabled and self.callback is None:
            self.callback = BigWorld.callback(0.1, self.tick)

    def set_preferences(self, settings):
        was_enabled = self.settings.enabled
        self.settings = settings
        if was_enabled and not settings.enabled:
            self.stop()
        elif settings.enabled and not was_enabled:
            self.schedule()

    def stop(self):
        if self.callback is not None:
            BigWorld.cancelCallback(self.callback)
            self.callback = None
        was_ready, self.ready = self.ready, False
        self.model = self.last_frame = self.replay_time = None
        if was_ready and self.view._isDAAPIInited():
            self.view.flashObject.as_setFrontlineEnabled(False)

    def tick(self):
        self.callback = None
        if _ACTIVE.get(self.view) is not self or not self.settings.enabled:
            return
        try:
            self.refresh()
        except Exception:
            _LOG.exception('Could not update the frontline')
            self.stop()
            return
        self.schedule()

    def refresh(self):
        view = self.view
        if not view._isDAAPIInited():
            return
        visitor = view.sessionProvider.arenaVisitor
        data = view.sessionProvider.getArenaDP()
        plugin = view.getPlugin('vehicles')
        if visitor is None or data is None or plugin is None:
            return
        roster = list(data.getVehiclesInfoIterator())
        teams = Counter(vehicle.team for vehicle in roster)
        if len(teams) != 2 or set(teams.values()) != {15}:
            return
        team = data.getNumberOfTeam()
        if team not in teams:
            return

        flash = view.flashObject
        if not self.ready:
            flash.as_setFrontlineEnabled(True)
            self.ready = True

        replay = BattleReplay.g_replayCtrl
        if replay is not None and replay.isTimeWarpInProgress:
            self._draw(flash, ([], []))
            return
        if replay is not None and replay.isPlaying:
            clock = replay.currentTime
            if self.replay_time is not None and clock < self.replay_time:
                self.model = None
                self.last_frame = None
            self.replay_time = clock

        low, high = view.getBoundingBox()
        bounds = ((low[0], low[1]), (high[0], high[1]))
        if self.model is None:
            self.model = Frontline(bounds)
        attached_id = data.getAttachedVehicleID() or data.getPlayerVehicleID()
        attached_tank = BigWorld.entity(attached_id) if attached_id else None
        position = world_position(attached_tank.position) if attached_tank is not None else None
        allies, spotted, living = read_positions(roster, plugin._entries, team, attached_id, position,
                                                 _LIVE_LOCATIONS, _matrix_position)
        period = visitor.getArenaPeriod()
        if period == ARENA_PERIOD.AFTERBATTLE:
            self._draw(flash, ([], []))
            return
        if period != ARENA_PERIOD.BATTLE:
            spotted = {}
        frame = self.model.update(allies, spotted, living, self.settings.distance)
        lines, fills = create_payload(bounds, frame.segments, frame.regions)
        lines, fills = smooth_paths(lines, fills)
        self._draw(flash, (lines, fills))

    def _draw(self, flash, frame):
        if frame != self.last_frame:
            flash.as_drawFrontline(*frame)
            self.last_frame = frame


def _populate(view):
    result = _ORIGINALS['_populate'](view)
    visitor = view.sessionProvider.arenaVisitor
    if visitor is not None and visitor.getArenaBonusType() == ARENA_BONUS_TYPE.REGULAR:
        overlay = Overlay(view)
        _ACTIVE[view] = overlay
        overlay.schedule()
    return result


def _dispose(view):
    overlay = _ACTIVE.pop(view, None)
    try:
        if overlay is not None:
            overlay.stop()
    except Exception:
        _LOG.exception('Could not dispose the frontline overlay')
    return _ORIGINALS['_dispose'](view)


def init():
    global _ui
    if _ORIGINALS:
        return
    for name, hook in (('_populate', _populate), ('_dispose', _dispose)):
        _ORIGINALS[name] = getattr(ClassicMinimapComponent, name)
        setattr(ClassicMinimapComponent, name, hook)
    try:
        from gui.mods.frontline_mod_ui import owner
        from gui.mods.frontline_settings import FrontlineSettings, SETTINGS_LINK
        _ui = owner()
        can_reopen = getattr(_ui.welcomes, 'can_reopen', lambda: False)
        _ui.settings.register(SETTINGS_LINK, 'frontlineSettings.swf',
                              lambda window: FrontlineSettings(window, _CONFIG, _apply_preferences, can_reopen()))
        _register_welcome()
    except Exception:
        _LOG.exception('Could not register the native Frontline UI')
    _LOG.info('Loaded')


def fini():
    global _ui
    if _ui is not None:
        from gui.mods.frontline_settings import SETTINGS_LINK

        _ui.welcomes.unregister('frontline')
        _ui.settings.unregister(SETTINGS_LINK)
        _ui = None
    for overlay in _ACTIVE.values():
        overlay.stop()
    _ACTIVE.clear()
    for name, hook in (('_populate', _populate), ('_dispose', _dispose)):
        current = getattr(ClassicMinimapComponent, name)
        if getattr(current, 'im_func', current) is hook:
            setattr(ClassicMinimapComponent, name, _ORIGINALS[name])
    _ORIGINALS.clear()


def _apply_preferences(value):
    for overlay in _ACTIVE.values():
        overlay.set_preferences(value)
    if value.enabled and _ui is not None:
        _register_welcome()


def _register_welcome():
    from gui.mods.frontline_welcome import build_payload

    _ui.welcomes.register('frontline', 10, 'frontlineWelcome.swf', _skip_automatic_welcome,
                          _save_welcome, build_payload)


def _skip_automatic_welcome():
    return not read_settings(_CONFIG).enabled or welcome_acknowledged(_CONFIG)


def _save_welcome():
    try:
        return acknowledge_welcome(_CONFIG)
    except (IOError, OSError):
        _LOG.exception('Could not save the Frontline welcome acknowledgement')
        return False
