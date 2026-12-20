"""Display World of Tanks friend presence changes in the hangar and battle HUD."""

import json
import os
import sys
import traceback
import weakref
from collections import OrderedDict

import BattleReplay
import BigWorld
import GUI
import Keys
import game
import ResMgr
import SoundGroups
from PlayerEvents import g_playerEvents

from gui.app_loader.settings import APP_NAME_SPACE
from gui.Scaleform.daapi.view.battle.shared.page import SharedPage
from gui.Scaleform.genConsts.PLAYERS_PANEL_STATE import PLAYERS_PANEL_STATE
from gui.Scaleform.Waiting import Waiting
from gui.shared.personality import ServicesLocator
from gui.shared.utils import getPlayerDatabaseID, getPlayerName
from gui.shared.utils.key_mapping import getBigworldKey
from gui import SystemMessages
from helpers import dependency, getClientLanguage
from helpers.gui_utils import setPixMode
from messenger.m_constants import PROTO_TYPE, USER_ACTION_ID, USER_TAG
from messenger.proto import proto_getter
from messenger.proto.events import g_messengerEvents
from messenger.proto.shared_find_criteria import FriendsFindCriteria
from messenger.proto.xmpp.jid import makeContactJID
from messenger.storage import MessengerStorageDescriptor, UsersStorage
from skeletons.gui.app_loader import ApplicationStateID, GuiGlobalSpaceID
from skeletons.gui.game_control import IGameSessionController


# Enable this before building to show a sample alert once when the HUD is ready.
_SHOW_TEST_NOTIFICATION = False

_PREFIX = '[TankmateSignal]'
_HANGAR_POSITION = (-0.96, -0.06, 0.0)
_BATTLE_FALLBACK_POSITION = (-0.95, -0.2, 0.0)
_BATTLE_LEFT_INSET = 0.025
_BATTLE_ANCHOR_COMPONENTS = ('playersPanel', 'battleMessenger', 'damagePanel')
_PLATE_TEXTURE_ROOT = 'gui/maps/icons/tankmate_signal/'
_PLATE_WIDTH = 256.0
_PLATE_HEIGHT = 84.0
_TEXT_RIGHT_PADDING = 20.0
_CAPTION_CAP_HEIGHT = 36 * 0.7  # Segoe UI capitals at the 36 px banner caption size
_STATUS_WIDTH = 160.0
_STATUS_HEIGHT = 22.0
# Below the battle friend announcement (204-282 px) and the Garage vehicle name, above the reticle.
_TOP_BANNER_INSET = 0.27
_TOP_BANNER_MIN_TOP = 290.0
_STACK_LIMIT = 3
_SHOW_DURATION = 5.0
_ROSTER_QUIET_TIME = 1.5
_ENTER_DURATION = 0.38
_EXIT_DURATION = 0.32
_MAX_ENTRY_STEP = 0.05
_NOTIFICATION_CHIME = 'gui_pbs_reward_item'
_WHISPER_WIDTH = 156.0
_ACTION_SLANT = 24.0
_CLASSIC_ACTION_INSETS = (_ACTION_SLANT / _WHISPER_WIDTH, 0.0, 0.0, 0.0)
_CONFIG_PATH = 'mods/configs/tankmate_signal.json'
_DEFAULT_WHISPER_HOTKEY = 'CTRL+T'
_DEFAULT_BANNER_STYLE = 'classic'
_WELCOME_BANNER_STYLE = 'comms'
_BANNER_SIZES = (85, 100, 115)
_DEFAULT_BANNER_SIZE = 100
_MODIFIER_KEYS = {
    'CTRL': (Keys.KEY_LCONTROL, Keys.KEY_RCONTROL),
    'ALT': (Keys.KEY_LALT, Keys.KEY_RALT),
    'SHIFT': (Keys.KEY_LSHIFT, Keys.KEY_RSHIFT),
}
_battle_page_ref = None
_original_register_component = None
_callback = None
_visible_popups = []
_scene = None
_test_notification_pending = _SHOW_TEST_NOTIFICATION
_original_handle_key_event = None
_pressed_whisper = None
_preview_popup = None
_roster_received = False
_whisper_catalog = None
_welcome_catalog = None
_whisper_hotkey = None
_whisper_hotkey_label = 'Ctrl+T'
_pressed_whisper_key = None
_MODS_SETTINGS_LINK = 'battle.0-tankmate-settings'
_SETTINGS_UI = 'tankmateSettings.swf'
_enabled = True
_banner_style = _DEFAULT_BANNER_STYLE
_banner_size = _DEFAULT_BANNER_SIZE
_FEATURES = ('presence_alerts', 'battle_announcement', 'roster_highlight', 'battle_vehicle_highlight')
_features = dict.fromkeys(_FEATURES, True)
_battle_friend_catalog = None
_battle_friends = None
_replay_friend_sample = False
_banner_catalog = None
_status_catalog = None
_banner_text_sizes = None
_settings_open = False
_settings_capture = None
_settings_capture_keys = set()
_welcome_read = False
_ui = None
_uninstall_battle_pm = None


def _has_presence(user):
    # BattleUserEntity can carry friend tags but has no global online status.
    return callable(getattr(user, 'isOnline', None))


class FriendPresence(object):
    users_storage = MessengerStorageDescriptor(UsersStorage)

    def __init__(self):
        self.online = None
        self.ready_at = None
        self.pending = OrderedDict()

    def reset(self):
        self.online = None
        self.ready_at = None
        self.pending.clear()

    def roster_loaded(self, now):
        if self.online is None:
            self.ready_at = now + _ROSTER_QUIET_TIME

    def friends(self):
        return (user for user in self.users_storage.getList(FriendsFindCriteria())
                if _has_presence(user))

    def initialize(self, now):
        if self.online is None and self.ready_at is not None and now >= self.ready_at:
            self.online = {user.getStorageKey(): bool(user.isOnline())
                           for user in self.friends()}
            self.ready_at = None
            _log('friends list ready (%d)' % len(self.online))

    def update(self, user, now):
        if not _has_presence(user) or not user.isFriend():
            return
        if self.online is None:
            if self.ready_at is not None:
                self.ready_at = now + _ROSTER_QUIET_TIME
            return

        friend_id = user.getStorageKey()
        online = bool(user.isOnline())
        previous = self.online.get(friend_id)
        self.online[friend_id] = online
        if previous is not None and previous != online:
            # A minimized session preserves every transition, including repeat friends.
            key = (friend_id, None if BigWorld.isWindowVisible() else object())
            self.pending.pop(key, None)
            self.pending[key] = (user.getName(), online)
            _log('friend status changed: %s' % ('online' if online else 'offline'))

    def update_membership(self, action, user):
        if self.online is None:
            return
        if action == USER_ACTION_ID.FRIEND_ADDED:
            if _has_presence(user):
                self.online[user.getStorageKey()] = bool(user.isOnline())
        elif action in (USER_ACTION_ID.FRIEND_REMOVED, USER_ACTION_ID.IGNORED_ADDED,
                        USER_ACTION_ID.TMP_IGNORED_ADDED):
            friend_id = user.getStorageKey()
            self.online.pop(friend_id, None)
            for key in list(self.pending):
                if key[0] == friend_id:
                    del self.pending[key]


_presence = FriendPresence()
_xmpp = proto_getter(PROTO_TYPE.XMPP)


class WhisperButton(object):
    def __init__(self, friend_key):
        self.friend_key = friend_key
        self.state = 'ready'

    def handleMouseClickEvent(self, _component, _position=None):
        if self.state == 'ready':
            _log('whisper button clicked')
            try:
                self.state = 'sent' if self._send_whisper() else 'failed'
            except Exception:
                self.state = 'failed'
                _log('whisper attempt failed')
                traceback.print_exc()
        return True

    def _send_whisper(self):
        if (not _enabled or not BigWorld.isWindowVisible() or _visible_scene() not in ('hangar', 'battle')
                or BattleReplay.isPlaying()):
            return False
        db_id, scope = self.friend_key
        user = _presence.users_storage.getUser(db_id, PROTO_TYPE.XMPP, scope)
        if user is None:
            _log('whisper skipped: friend unavailable')
            return False
        xmpp = _xmpp.get()
        if not xmpp.isConnected() or xmpp.messages.isInCooldown():
            _log('whisper skipped: chat disconnected or cooling down')
            return False
        if dependency.instance(IGameSessionController).isPrivateMessagesForbidden:
            _log('whisper skipped: private messages restricted')
            return False
        # The XMPP sender requires an existing private chat session.
        opened = xmpp.messages.startChatSession(db_id, user.getName())
        if not opened or (isinstance(opened, tuple) and not opened[0]):
            _log('whisper skipped: could not open a private chat session')
            return False
        message_key = 'message' if _visible_scene() == 'battle' else 'message_hangar'
        body = _whisper_strings()[message_key]
        own_id = getPlayerDatabaseID()
        accepted = []

        def on_message_received(message, channel):
            if message.accountDBID == own_id and channel.getID().getDatabaseID() == db_id:
                accepted.append(True)

        # The sender returns None even on success. The client emits the local echo
        # synchronously after accepting an outgoing message through its filters.
        events = g_messengerEvents.channels
        events.onMessageReceived += on_message_received
        try:
            xmpp.messages.sendChatMessage(makeContactJID(db_id), body)
        finally:
            events.onMessageReceived -= on_message_received
        _log('whisper accepted by private chat' if accepted else 'whisper was not accepted by private chat')
        return bool(accepted)


class PreviewWhisperButton(WhisperButton):
    def __init__(self):
        WhisperButton.__init__(self, None)

    def _send_whisper(self):
        return True


def _language_candidates():
    locale = (getClientLanguage() or 'en').lower().replace('_', '-')
    if locale in ('zh', 'zh-hans', 'zh-sg', 'zh-cn-sg'):
        locale = 'zh-cn'
    elif locale in ('zh-hant', 'zh-hk', 'zh-mo'):
        locale = 'zh-tw'
    if locale.replace('-', '').isalnum():
        return (locale, locale.split('-', 1)[0], 'en')
    return ('en',)


def _status_texture(online):
    suffix = 'online.png' if online else 'offline.png'
    for candidate in _language_candidates():
        texture = _PLATE_TEXTURE_ROOT + 'status-' + candidate + '-' + suffix
        if ResMgr.isFile(texture):
            return texture
    return _PLATE_TEXTURE_ROOT + 'status-en-' + suffix


def _whisper_strings():
    global _whisper_catalog
    if _whisper_catalog is None:
        section = ResMgr.openSection(_PLATE_TEXTURE_ROOT + 'whisper-labels.json')
        _whisper_catalog = json.loads(section.asBinary)
    return _localized_strings(_whisper_catalog)


def _banner_styles():
    global _banner_catalog
    if _banner_catalog is None:
        section = ResMgr.openSection(_PLATE_TEXTURE_ROOT + 'banner-styles.json')
        # Keep the presentation order in the catalog and save stable IDs in the config.
        catalog = json.loads(section.asBinary)
        for style in catalog['styles']:
            typography = style.get('typography')
            if typography:
                for state in ('online', 'offline', 'passive'):
                    design = typography.copy()
                    design.update(style[state])
                    style[state] = design
        _banner_catalog = (OrderedDict((style['id'], style) for style in catalog['styles']),
                           catalog['labels'], catalog['sizeLabels'])
    return _banner_catalog


def _status_labels():
    global _status_catalog
    if _status_catalog is None:
        section = ResMgr.openSection(_PLATE_TEXTURE_ROOT + 'status-labels.json')
        _status_catalog = json.loads(section.asBinary)
    return _localized_strings(_status_catalog)


def _localized_strings(catalog):
    for candidate in _language_candidates():
        if candidate in catalog:
            return catalog[candidate]
    return catalog['en']


def _whisper_texture(state, hovered=False):
    suffix = 'ready-hover' if state == 'ready' and hovered else state
    for candidate in _language_candidates():
        texture = _PLATE_TEXTURE_ROOT + 'whisper-' + candidate + '-' + suffix + '.png'
        if ResMgr.isFile(texture):
            return texture
    return _PLATE_TEXTURE_ROOT + 'whisper-en-' + suffix + '.png'


def _image_layer(path, x, y, width, height):
    return dict(path=path, x=x, y=y, width=width, height=height)


def _caption(role, text, slot, color, size, align='left', clan=''):
    x, y, width, height = slot
    return dict(role=role, text=text, clan=clan, x=x, y=y, width=width, height=height,
                color=int(color.lstrip('#'), 16), size=size, align=align, bold=role == 'friendName')


def _styled_caption(design, key, role, text, color, align='left', clan=''):
    slot = design[key]
    caps = bool(design.get(key + 'Caps'))
    if caps:
        text = text.upper()
    size = design.get(key + 'Size', int(round(slot[3] * (0.87 if key == 'name' else 0.8))))
    label = _caption(role, text, slot, design.get(key + 'Color', color),
                     size, design.get(key + 'Align', align), clan)
    label['bannerFont'] = 'Arial'
    label['bold'] = label['bold'] or caps or bool(design.get(key + 'Bold'))
    if clan:
        label['clanBold'] = caps or bool(design.get('clanBold'))
        label['clanSize'] = design.get('clanSize', max(11, size - 2))
    label['aspect'] = design.get(key + 'Aspect', 1.0)
    return label


def _styled_caption_image(design, key, role, caption, color, align='left', hovered=False):
    global _banner_text_sizes
    if _banner_text_sizes is None:
        section = ResMgr.openSection(_PLATE_TEXTURE_ROOT + 'banner-text-sizes.json')
        _banner_text_sizes = json.loads(section.asBinary)
    color = design.get(key + 'Color', color).lstrip('#')
    if hovered:
        color = 'FFFFFF' if int(color, 16) >= 0x404040 else '52402A'
    face = '-bold' if design.get(key + 'Bold') else ''
    face = '-caps' if design.get(key + 'Caps') else face
    font = design.get(key + 'Font')
    if font:
        face += '-' + font.lower()
    suffix = face + '-' + color.lower()
    for locale in _language_candidates():
        name = 'text-%s-%s%s' % (locale, caption, suffix)
        if name in _banner_text_sizes:
            break
    entry = _banner_text_sizes[name]
    source_width, source_height = entry[0], entry[1]
    x, y, width, height = design[key]
    ink_height = design.get(key + 'InkHeight', height * 0.71)
    aspect = design.get(key + 'Aspect', 1.0)
    preferred_scale = ink_height / float(source_height)
    horizontal_scale = min(preferred_scale * aspect, width / float(source_width))
    # Allow up to 25% additional horizontal compression before reducing height.
    vertical_scale = min(preferred_scale, horizontal_scale / (aspect * 0.75))
    text_width, text_height = source_width * horizontal_scale, source_height * vertical_scale
    if design.get(key + 'Align', align) == 'center':
        x += (width - text_width) / 2.0
    else:
        # The caption texture has one transparent pixel before its first glyph.
        x -= horizontal_scale
    top = y + (height - text_height) / 2.0
    center_y = design.get(key + 'CenterY')
    if center_y is not None and len(entry) > 2:
        # Centre the capital-letter band, not the whole ink box: descenders such as
        # in "мережі" would otherwise pull the line up relative to an adjacent dot.
        cap_center = entry[2] - _CAPTION_CAP_HEIGHT / 2.0
        top = center_y - cap_center * vertical_scale
    layer = _image_layer(_PLATE_TEXTURE_ROOT + name + '.png', x, top, text_width, text_height)
    layer['role'] = role
    return layer


def _styled_banner_sample(style, state, design, name, clan, shortcut):
    width, height = design['size']
    images = [_image_layer(_PLATE_TEXTURE_ROOT + 'plate-' + style + '-' + state + '.png', 0, 0, width, height)]
    labels = [_styled_caption(design, 'name', 'friendName', name, '#EDE6D9', clan=clan)]
    if 'art' in design:
        # Client artwork is referenced in place; a later client may drop it.
        path, x, y, art_width, art_height = design['art']
        if ResMgr.isFile(path):
            images.append(dict(_image_layer(path, x, y, art_width, art_height), role='art'))
    caption = 'offline' if state == 'offline' else 'online'
    status_color = design.get('stateColor', '#E16D5D' if state == 'offline' else '#9CC280')
    images.append(_styled_caption_image(design, 'status', 'friendStatus', caption, status_color))
    if 'action' in design:
        images.append(_styled_caption_image(design, 'message', 'whisper', 'ready', '#F1EADB', 'center'))
        labels.append(_styled_caption(design, 'hotkey', 'whisperHotkey', shortcut, '#AFA795', 'center'))
    return dict(width=width, height=height, images=images, labels=labels)


def _stack_limit():
    # Stacked top-centre banners would reach down over the reticle.
    if _banner_style != _DEFAULT_BANNER_STYLE and _banner_styles()[0][_banner_style].get('placement'):
        return 1
    return _STACK_LIMIT


def _banner_scale(screen_height):
    return max(0.75, min(screen_height / 1080.0, 1.75))


def _classic_text_rows(height, name_height, status_height, scale):
    gap = round(14.0 * scale)
    top = round((height - name_height - gap - status_height) / 2.0)
    return top, top + name_height + round(7.0 * scale), top + name_height + gap


def _classic_measure(text, font):
    field = GUI.Text(text)
    field.font = font
    return field.stringDimensions(text)


def _classic_banner_sample(online, name, clan, shortcut):
    scale = _banner_scale(GUI.screenResolution()[1])
    name_width, name_height = _classic_measure(name, 'default_medium.font')
    clan_width, clan_height = _classic_measure(clan, 'default_medium.font') if clan else (0, 0)
    clan_offset = name_width + round(8.0 * scale)
    line_width = clan_offset + clan_width if clan else name_width
    status_width, status_height = round(_STATUS_WIDTH * scale), round(_STATUS_HEIGHT * scale)
    text_x = round(76.0 * scale)
    body_width = max(_PLATE_WIDTH * scale, max(line_width, status_width) + (76.0 + _TEXT_RIGHT_PADDING) * scale)
    height = max(_PLATE_HEIGHT * scale, name_height + round(14.0 * scale) + status_height + 20.0 * scale)
    button_width = 0
    if online:
        hint_width, hint_height = _classic_measure(shortcut, 'default_small.font')
        keycap_width = max(round(78.0 * scale), hint_width + round(16.0 * scale))
        keycap_height = hint_height + round(8.0 * scale)
        button_width = max(round(_WHISPER_WIDTH * scale), keycap_width + round(36.0 * scale))
        height = max(height, keycap_height + 48.0 * scale)
    width = body_width + button_width
    text_y, rule_y, status_y = _classic_text_rows(height, name_height, status_height, scale)
    profile_size = round(48.0 * scale)
    images = [
        _image_layer(_PLATE_TEXTURE_ROOT + 'plate.png', 0, 0, width, height),
        _image_layer(_PLATE_TEXTURE_ROOT + ('profile-online.png' if online else 'profile-offline.png'),
                     round(14.0 * scale), round((height - profile_size) / 2.0), profile_size, profile_size),
        dict(_image_layer(_PLATE_TEXTURE_ROOT + 'status-rule.png', text_x, rule_y,
                          round(136.0 * scale), round(2.0 * scale)), color=0x9CC280 if online else 0xE16D5D),
        _image_layer(_status_texture(online), text_x, status_y, status_width, status_height),
    ]
    labels = [_caption('friendName', name, (text_x, text_y, name_width + 4, name_height + 4),
                       '#EEEDE9', name_height)]
    labels[0]['bold'] = False
    if clan:
        labels.append(_caption('clanTag', clan, (text_x + clan_offset,
                               text_y + round((name_height - clan_height) / 2.0), clan_width + 4, clan_height + 4),
                               '#B2AA98', clan_height))
    if online:
        images.append(_image_layer(_whisper_texture('ready'), body_width, 0, button_width, height))
        if shortcut:
            center = body_width + (button_width + _ACTION_SLANT * scale) / 2.0
            keycap = (round(center - keycap_width / 2.0), round(height * 0.58), keycap_width, keycap_height)
            images.append(_image_layer(_PLATE_TEXTURE_ROOT + 'shortcut-keycap.png', *keycap))
            labels.append(_caption('whisperHotkey', shortcut, keycap, '#F1EADB', hint_height, 'center'))
    return dict(width=width, height=height, images=images, labels=labels)


def _preview_identity():
    name = getPlayerName()
    if isinstance(name, (str, type(u''))) and name:
        db_id = getPlayerDatabaseID()
        user = _presence.users_storage.getUser(db_id) if db_id else None
        return name, _clan_tag(user)
    return 'SteelFox', 'WOLF'


def _banner_previews(style, design, shortcut):
    name, clan = _preview_identity()
    clan = '[%s]' % clan if clan else ''
    if style == _DEFAULT_BANNER_STYLE:
        return [_classic_banner_sample(online, name, clan, shortcut) for online in (True, False)]
    return [_styled_banner_sample(style, state, design[state], name, clan, shortcut)
            for state in ('online', 'offline')]


def _load_settings():
    global _enabled, _welcome_read, _banner_style, _banner_size, _replay_friend_sample
    _enabled = True
    _welcome_read = False
    _banner_style = _DEFAULT_BANNER_STYLE
    _banner_size = _DEFAULT_BANNER_SIZE
    _replay_friend_sample = False
    _features.update(dict.fromkeys(_FEATURES, True))
    shortcut = _DEFAULT_WHISPER_HOTKEY
    try:
        with open(_CONFIG_PATH, 'rb') as settings_file:
            settings = json.load(settings_file)
            shortcut = settings.get('whisper_hotkey', shortcut)
            _enabled = settings.get('enabled', True) is not False
            _welcome_read = settings.get('welcome_read', False) is True
            _replay_friend_sample = settings.get('replay_friend_sample', False) is True
            _features.update((key, settings.get(key, True) is not False) for key in _FEATURES)
            if 'battle_vehicle_highlight' not in settings:
                # Keep either legacy opt-out when the two effects become one setting.
                _features['battle_vehicle_highlight'] = all(settings.get(key, True) is not False
                                                            for key in ('battle_markers', 'enemy_outline'))
            style = settings.get('banner_style')
            if isinstance(style, (str, type(u''))) and style in _banner_styles()[0]:
                _banner_style = style
            size = settings.get('banner_size')
            if type(size) is int and size in _BANNER_SIZES:
                _banner_size = size
    except IOError:
        pass
    except (ValueError, AttributeError):
        _log('invalid settings file; using Ctrl+T')
    if not _set_whisper_hotkey(shortcut):
        _log('invalid whisper hotkey; using Ctrl+T')
        _set_whisper_hotkey(_DEFAULT_WHISPER_HOTKEY)


def _parse_whisper_hotkey(shortcut):
    if shortcut == '':
        return None, ''
    parts = shortcut.upper().replace(' ', '').split('+')
    modifiers, key_name = parts[:-1], parts[-1]
    if (not key_name or any(item not in _MODIFIER_KEYS for item in modifiers)
            or len(set(modifiers)) != len(modifiers)
            or not key_name.replace('_', '').isalnum()):
        raise ValueError('invalid shortcut')
    key = getattr(Keys, 'KEY_' + key_name)
    excluded = set(value for pair in _MODIFIER_KEYS.values() for value in pair)
    excluded.update(getattr(Keys, name, None) for name in (
        'KEY_NONE', 'KEY_LEFTMOUSE', 'KEY_RIGHTMOUSE', 'KEY_MIDDLEMOUSE', 'KEY_RETURN', 'KEY_ESCAPE'))
    if key in excluded:
        raise ValueError('invalid shortcut key')
    return (key, set(modifiers)), '+'.join([item.title() for item in modifiers] + [key_name])


def _set_whisper_hotkey(shortcut):
    global _whisper_hotkey, _whisper_hotkey_label
    try:
        binding, label = _parse_whisper_hotkey(shortcut)
    except (ValueError, AttributeError, TypeError):
        return False
    _whisper_hotkey, _whisper_hotkey_label = binding, label
    return True


def _save_config(updates):
    try:
        with open(_CONFIG_PATH, 'rb') as stream:
            settings = json.load(stream)
        if not isinstance(settings, dict):
            settings = {}
    except (IOError, ValueError):
        settings = {}
    settings.update(updates)
    directory = os.path.dirname(_CONFIG_PATH)
    if not os.path.isdir(directory):
        os.makedirs(directory)
    temporary, backup = _CONFIG_PATH + '.tmp', _CONFIG_PATH + '.bak'
    try:
        with open(temporary, 'wb') as stream:
            stream.write((json.dumps(settings, indent=2) + '\n').encode('utf-8'))
        had_original = os.path.isfile(_CONFIG_PATH)
        if had_original:
            # Python 2.7 on Windows cannot rename over an existing file.
            if os.path.exists(backup):
                os.remove(backup)
            os.rename(_CONFIG_PATH, backup)
        try:
            os.rename(temporary, _CONFIG_PATH)
        except OSError:
            if had_original:
                os.rename(backup, _CONFIG_PATH)
            raise
        if had_original:
            try:
                os.remove(backup)
            except OSError:
                pass
    finally:
        if os.path.isfile(temporary):
            os.remove(temporary)


def _acknowledge_welcome():
    global _welcome_read
    try:
        _save_config({'welcome_read': True})
    except (IOError, OSError):
        _log('could not save welcome acknowledgement')
        SystemMessages.pushMessage(_whisper_strings()['settings_save_error'], type=SystemMessages.SM_TYPE.Warning)
        return False
    _welcome_read = True
    return True


def _welcome_strings():
    global _welcome_catalog
    if _welcome_catalog is None:
        section = ResMgr.openSection(_PLATE_TEXTURE_ROOT + 'welcome-labels.json')
        _welcome_catalog = json.loads(section.asBinary)
    return _localized_strings(_welcome_catalog)


def _xvm_installed():
    # Asked at use time: XVM's package may load after this one.
    return 'xvm_main' in sys.modules


def _battle_friend_strings():
    global _battle_friend_catalog
    if _battle_friend_catalog is None:
        section = ResMgr.openSection(_PLATE_TEXTURE_ROOT + 'battle-friend-labels.json')
        if section is None:
            return {}
        _battle_friend_catalog = json.loads(section.asBinary)
    strings = _localized_strings(_battle_friend_catalog)
    if _xvm_installed():
        strings = dict(strings)
        for key in ('roster_highlight', 'battle_vehicle_highlight', 'welcome'):
            strings[key] = strings['xvm_' + key]
    return strings


def _welcome_payload():
    strings = _welcome_strings()
    whisper = _whisper_strings()
    battle_friends = _battle_friend_strings()
    contacts_title, back, next_page, ally, enemy = strings['page_labels']
    message_key = 'message' if _whisper_hotkey_label else 'message_mouse'
    contact_banner = _styled_banner_sample(_WELCOME_BANNER_STYLE, 'online',
                                           _banner_styles()[0][_WELCOME_BANNER_STYLE]['online'],
                                           'IronFox_7', '', _whisper_hotkey_label)
    friends_note = strings.get('battle_note', battle_friends.get('welcome', ''))
    battle_details = strings.get('battle_points') or [battle_friends[key] for key in
                      ('battle_announcement', 'roster_highlight', 'battle_vehicle_highlight')
                      if key in battle_friends]
    if _xvm_installed() and battle_friends:
        friends_note = battle_friends['welcome']
        battle_details = [battle_details[0], battle_friends['battle_vehicle_highlight']]
    return {'title': 'Tankmate Signal', 'contactsTitle': contacts_title,
            'friendsTitle': battle_friends.get('many', strings['headings'][0]),
            'backLabel': back, 'nextLabel': next_page, 'allyLabel': ally, 'enemyLabel': enemy,
            'alerts': strings['alerts'], 'message': strings[message_key].format(
                button=whisper['ready'], hotkey=_whisper_hotkey_label),
            'battle': strings['battle'],
            'friends': friends_note,
            'battleDetails': battle_details,
            'settings': strings['settings'].format(mods=whisper['settings_mods']),
            'gotIt': strings['got_it'], 'contactBanner': contact_banner}


def _on_settings_opened():
    global _settings_open
    _settings_open = True
    _hide_popups(stop_sound=True)


def _on_settings_closed():
    global _settings_open
    _settings_open = False
    _hide_preview()


def _make_settings_panel(window):
    _on_settings_opened()
    can_reopen = getattr(_ui.welcomes, 'can_reopen', None) if _ui is not None else None
    return ModsSettings(window, can_reopen is not None and can_reopen())


def _register_ui():
    global _ui
    if _ui is not None:
        return
    try:
        from gui.mods.tankmate_mod_ui import owner
        _ui = owner()
        _ui.settings.register(_MODS_SETTINGS_LINK, _SETTINGS_UI, _make_settings_panel)
        _register_welcome()
    except (ImportError, AttributeError):
        _log('native Mods UI unavailable; using JSON configuration')


def _register_welcome():
    _ui.welcomes.register('tankmate', 20, 'tankmateWelcome.swf', lambda: not _enabled or _welcome_read,
                          _acknowledge_welcome, _welcome_payload)


class ModsSettings(object):
    welcome_key = 'tankmate'

    def __init__(self, window, welcome_available=False):
        self.window = window
        self.welcome_available = welcome_available
        self.shortcut = self.saved_shortcut = _whisper_hotkey_label
        self.enabled = self.saved_enabled = _enabled
        self.style = self.saved_style = _banner_style
        self.size = self.saved_size = _banner_size
        self.features, self.saved_features = dict(_features), dict(_features)
        self.capturing = False
        self.error = False

    @property
    def dirty(self):
        return (self.shortcut != self.saved_shortcut or self.enabled != self.saved_enabled
                or self.style != self.saved_style or self.size != self.saved_size
                or self.features != self.saved_features)

    def stage(self, shortcut):
        try:
            _, label = _parse_whisper_hotkey(shortcut)
        except (ValueError, AttributeError, TypeError):
            self.error = 'invalid'
            return False
        self.shortcut = label
        self.error = False
        return True

    def apply(self):
        global _banner_style, _banner_size
        self._set_capturing(False)
        if not self.dirty:
            self.sync_ui()
            return True
        try:
            updates = {'whisper_hotkey': self.shortcut, 'enabled': self.enabled, 'banner_style': self.style}
            if self.size != self.saved_size:
                updates['banner_size'] = self.size
            updates.update((key, self.features[key]) for key in _FEATURES
                           if self.features[key] != self.saved_features[key])
            _save_config(updates)
        except (IOError, OSError):
            self.error = 'save'
            _log('could not save mod settings')
            SystemMessages.pushMessage(_whisper_strings()['settings_save_error'], type=SystemMessages.SM_TYPE.Warning)
            self.sync_ui()
            return False
        _set_whisper_hotkey(self.shortcut)
        _features.update(self.features)
        self.saved_features = dict(self.features)
        _set_enabled(self.enabled)
        if not _features['presence_alerts']:
            _presence.pending.clear()
            _hide_popups(stop_sound=True)
        _banner_style = self.saved_style = self.style
        _banner_size = self.saved_size = self.size
        self.saved_shortcut, self.saved_enabled = self.shortcut, self.enabled
        self.error = False
        self.sync_ui()
        return True

    def close(self):
        self._set_capturing(False)
        _on_settings_closed()

    def _set_capturing(self, active):
        global _settings_capture
        self.capturing = active
        if active:
            _settings_capture = self
        elif _settings_capture is self:
            _settings_capture = None

    def sync_ui(self):
        strings = _whisper_strings()
        styles, banner_labels, size_labels = _banner_styles()
        banner_strings = _localized_strings(banner_labels)
        feature_strings = _battle_friend_strings()
        online_label, offline_label = _status_labels()
        caption = '...' if self.capturing else (self.shortcut or strings['settings_disabled'])
        if self.capturing and self.error == 'invalid':
            caption = strings['settings_invalid']
        self.window.flashObject.as_setTankmateSettings({
            'hotkeyLabel': strings['settings_hotkey'], 'shortcutLabel': caption,
            'modsLabel': strings['settings_mods'],
            'welcomeLabel': strings['settings_show_welcome'] if self.welcome_available else '',
            'enabledLabel': strings['settings_enabled'], 'enabled': self.enabled,
            'onlinePreviewLabel': strings['settings_online_preview'],
            'offlinePreviewLabel': strings['settings_offline_preview'], 'settingsLink': _MODS_SETTINGS_LINK,
            'bannerStyleLabel': banner_strings[0], 'bannerStyleLabels': banner_strings[1:],
            'bannerStyle': list(styles).index(self.style),
            'bannerSizeLabel': _localized_strings(size_labels),
            'bannerSizeLabels': ['%d%%' % size for size in _BANNER_SIZES],
            'bannerSize': _BANNER_SIZES.index(self.size),
            'bannerOnlineLabel': online_label, 'bannerOfflineLabel': offline_label,
            'bannerPreviews': _banner_previews(self.style, styles[self.style], self.shortcut),
            'contactsHeading': feature_strings.get('contacts', ''),
            'battleHeading': feature_strings.get('in_battle', ''),
            'featureOptions': [{'key': key, 'label': feature_strings.get(key, ''), 'value': self.features[key]}
                               for key in _FEATURES] if feature_strings else [],
            'capturing': self.capturing, 'dirty': self.dirty})

    def on_change(self, value):
        previous_selection = self.style, self.shortcut, self.size
        action = value.get('action')
        if action == 'enabled' and isinstance(value.get('value'), bool):
            self.enabled = value['value']
        elif action == 'feature' and isinstance(value.get('key'), (str, type(u''))):
            key = value['key']
            if key in self.features and isinstance(value.get('value'), bool):
                self._set_capturing(False)
                self.features[key] = value['value']
        elif action == 'banner_style':
            index = value.get('index')
            styles = _banner_styles()[0]
            if type(index) in (int, float) and index in range(len(styles)):
                self.style = list(styles)[int(index)]
        elif action == 'banner_size':
            index = value.get('index')
            if type(index) in (int, float) and index in range(len(_BANNER_SIZES)):
                self.size = _BANNER_SIZES[int(index)]
        elif action == 'preview_banner' and isinstance(value.get('online'), bool):
            _show_preview(value['online'], self.style, self.shortcut, self.size)
        elif action == 'capture':
            self._set_capturing(True)
            self.error = False
        elif action == 'cancel_capture':
            self._set_capturing(False)
        elif action == 'key' and self.capturing:
            self._capture_key(getBigworldKey(value.get('code')))
        if _preview_popup is not None and previous_selection != (self.style, self.shortcut, self.size):
            _show_preview(_preview_popup.online, self.style, self.shortcut, self.size)
        self.sync_ui()

    def capture_native_key(self, event):
        previous = self.shortcut
        self._capture_key(event.key, (event.isCtrlDown(), event.isAltDown(), event.isShiftDown()))
        if _preview_popup is not None and previous != self.shortcut:
            _show_preview(_preview_popup.online, self.style, self.shortcut, self.size)
        self.sync_ui()

    def _capture_key(self, key, pressed_modifiers=None):
        if key == Keys.KEY_NONE:
            return
        if key == Keys.KEY_ESCAPE:
            self._set_capturing(False)
        elif key in (Keys.KEY_BACKSPACE, Keys.KEY_DELETE):
            self.stage('')
            self._set_capturing(False)
        elif not any(key in keys for keys in _MODIFIER_KEYS.values()):
            names = [name[4:] for name in dir(Keys) if name.startswith('KEY_') and getattr(Keys, name) == key]
            modifier_order = ('CTRL', 'ALT', 'SHIFT')
            if pressed_modifiers is not None:
                modifiers = [name for name, pressed in zip(modifier_order, pressed_modifiers) if pressed]
            else:
                modifiers = [name for name in modifier_order
                             if any(BigWorld.isKeyDown(code) for code in _MODIFIER_KEYS[name])]
            if names and self.stage('+'.join(modifiers + [min(names, key=len)])):
                self._set_capturing(False)


class _BannerText(object):
    def __init__(self, label, scale):
        self.box = label
        self.component = GUI.Text(b'')
        NotificationPlate._set_pixel_layout(self.component)
        if label.get('bannerFont'):
            self.component.font = 'tankmate_banner_bold.font' if label['bold'] else 'tankmate_banner.font'
        else:
            self.component.font = 'default_medium.font' if label['size'] >= 16 else 'default_small.font'
        self.component.explicitSize = True
        self.width = label['width'] * scale
        self.height = label['height'] * scale
        self.font_height = min(self.height, label['size'] * scale)
        self.x, self.y = label['x'] * scale, label['y'] * scale
        self.set_text(label['text'])

    def set_text(self, text):
        text = text if isinstance(text, bytes) else text.encode('utf-8')
        component = self.component
        width, height = component.stringDimensions(text)
        width *= self.box.get('aspect', 1.0)
        factor = min(self.width / max(1.0, width), self.font_height / max(1.0, height))
        self.text_width, self.text_height = round(width * factor), round(height * factor)
        component.text = text
        component.size = (max(1, self.text_width), max(1, self.text_height))
        self.set_color(self.box['color'])

    def set_color(self, rgb):
        self.component.colour = _rgba(rgb)

    def place(self, x, y):
        offset = (self.width - self.text_width) / 2.0 if self.box['align'] == 'center' else 0
        self.component.position = (round(x + self.x + offset),
                                   round(y + self.y + max(0, self.height - self.text_height) / 2.0), 0.1)


def _rgba(rgb):
    return rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255, 255


def _size_classic_text(component, text, scale):
    width, height = component.stringDimensions(text)
    if scale != 1.0:
        width, height = max(1, round(width * scale)), max(1, round(height * scale))
        component.explicitSize = True
        component.size = (width, height)
    return width, height


class NotificationPlate(object):
    def __init__(self, name, online, shown_at, whisper_to=None, clan_tag='', preview=False, style=None,
                 shortcut=None, banner_size=None):
        style = style or _banner_style
        self.online = online
        screen_width, screen_height = GUI.screenResolution()
        size_factor = (_banner_size if banner_size is None else banner_size) / 100.0
        self.scale = _banner_scale(screen_height) * size_factor
        self.frame_time = shown_at
        self.entry_elapsed = 0.0
        self.expires_at = shown_at + _SHOW_DURATION
        self.sound = None
        self.paused_at = None
        self.whisper_action = WhisperButton(whisper_to) if whisper_to is not None else None
        self.whisper_bounds = None
        self.whisper = None
        self.shortcut = _whisper_hotkey_label if shortcut is None else shortcut
        self.preview_binding = None
        if preview and online:
            self.whisper_action = PreviewWhisperButton()
            self.preview_binding, _ = _parse_whisper_hotkey(self.shortcut)
        self.styled = style != _DEFAULT_BANNER_STYLE
        self.placement = _banner_styles()[0][style].get('placement') if self.styled else None
        show_action = self.whisper_action is not None
        if self.styled:
            state = ('online' if show_action else 'passive') if online else 'offline'
            design = _banner_styles()[0][style][state]
            width, height = design['size']
            # Keep wide variants clear of the center of the play area.
            max_width = min(400 * self.scale, screen_width * 0.22 * size_factor)
            self.scale = min(self.scale, max_width / width, (screen_height / 8.0 - 2) / height)
            self._build_styled(style, state, design, name, clan_tag)
        else:
            self._build_classic(name, online, clan_tag, show_action, size_factor)
            fit = min(1.0, (screen_width / 2.0 - 2) / self.width,
                      (screen_height / 8.0 - 2) / self.height)
            if fit < 1.0:
                self.scale *= fit
                self._build_classic(name, online, clan_tag, show_action, size_factor * fit)
        if self.width >= screen_width / 2.0 or self.height >= screen_height / 8.0:
            raise ValueError('Notification plate exceeds the viewport limits')

    def _build_classic(self, name, online, clan_tag, show_action, text_scale):
        self.whisper_slant = _CLASSIC_ACTION_INSETS
        self.name = GUI.Text(name)
        self._set_pixel_layout(self.name)
        self.name.font = 'default_medium.font'
        self.name.colour = (238, 237, 233, 255)
        name_width, self.name_height = _size_classic_text(self.name, name, text_scale)
        self.clan = None
        if clan_tag:
            self.clan = GUI.Text('[' + clan_tag + ']')
            self._set_pixel_layout(self.clan)
            self.clan.font = self.name.font
            self.clan.colour = (178, 170, 152, 255)
            self.clan_offset = name_width + round(8.0 * self.scale)
            clan_width, self.clan_height = _size_classic_text(self.clan, '[' + clan_tag + ']', text_scale)
            name_width = self.clan_offset + clan_width
        self.text_inset = 76.0 * self.scale
        profile_texture = 'profile-online.png' if online else 'profile-offline.png'
        self.profile = GUI.Simple(_PLATE_TEXTURE_ROOT + profile_texture)
        self._set_pixel_layout(self.profile)
        self.profile.materialFX = GUI.Simple.eMaterialFX.BLEND
        self.profile.size = (round(48.0 * self.scale), round(48.0 * self.scale))
        self.rule = GUI.Simple(_PLATE_TEXTURE_ROOT + 'status-rule.png')
        self._set_pixel_layout(self.rule)
        self.rule.materialFX = GUI.Simple.eMaterialFX.BLEND
        self.rule.size = (round(136.0 * self.scale), round(2.0 * self.scale))
        self.rule.colour = (156, 194, 128, 255) if online else (225, 109, 93, 255)
        self.status = GUI.Simple(_status_texture(online))
        self._set_pixel_layout(self.status)
        self.status.materialFX = GUI.Simple.eMaterialFX.BLEND
        status_width = round(_STATUS_WIDTH * self.scale)
        status_height = round(_STATUS_HEIGHT * self.scale)
        self.status.size = (status_width, status_height)
        self.line_gap = round(14.0 * self.scale)
        self.text_height = self.name_height + self.line_gap + status_height
        self.whisper_hint = None
        self.keycap = None
        self.whisper_width = self.whisper_height = 0
        if show_action:
            self.whisper = GUI.Simple(_whisper_texture('ready'))
            self._set_pixel_layout(self.whisper)
            self.whisper.materialFX = GUI.Simple.eMaterialFX.BLEND
            self.whisper_width = round(_WHISPER_WIDTH * self.scale)
            self.whisper_hint = GUI.Text(self.shortcut)
            self._set_pixel_layout(self.whisper_hint)
            self.whisper_hint.font = 'default_small.font'
            self.whisper_hint.colour = (241, 234, 219, 255)
            self.hint_width, self.hint_height = _size_classic_text(self.whisper_hint, self.shortcut, text_scale)
            self.keycap = GUI.Simple(_PLATE_TEXTURE_ROOT + 'shortcut-keycap.png')
            self._set_pixel_layout(self.keycap)
            self.keycap.materialFX = GUI.Simple.eMaterialFX.BLEND
            self.keycap_width = max(round(78.0 * self.scale), self.hint_width + round(16.0 * self.scale))
            self.keycap_height = self.hint_height + round(8.0 * self.scale)
            self.keycap.size = (self.keycap_width, self.keycap_height)
            self.keycap.visible = self.whisper_hint.visible = bool(self.shortcut)
            self.whisper_width = max(self.whisper_width, self.keycap_width + round(36.0 * self.scale))
        self.height = max(_PLATE_HEIGHT * self.scale, self.text_height + 20.0 * self.scale)
        if self.whisper is not None:
            self.height = max(self.height, self.keycap_height + 48.0 * self.scale)
            self.whisper_height = self.height
            self.whisper.size = (self.whisper_width, self.whisper_height)
        text_padding = self.text_inset + _TEXT_RIGHT_PADDING * self.scale
        content_width = max(name_width, status_width)
        self.width = max(_PLATE_WIDTH * self.scale, content_width + text_padding) + self.whisper_width
        self._make_backdrop(_PLATE_TEXTURE_ROOT + 'plate.png')
        self.backdrop.addChild(self.name, 'friendName')
        self.backdrop.addChild(self.status, 'friendStatus')
        self.backdrop.addChild(self.profile, 'profile')
        self.backdrop.addChild(self.rule, 'statusRule')
        if self.clan is not None:
            self.backdrop.addChild(self.clan, 'clanTag')
        if self.whisper is not None:
            self.backdrop.addChild(self.whisper, 'whisper')
            self.backdrop.addChild(self.keycap, 'shortcutKeycap')
            self.backdrop.addChild(self.whisper_hint, 'whisperHotkey')

    def _build_styled(self, style, state, design, name, clan_tag):
        sample = _styled_banner_sample(style, state, design, name, '[%s]' % clan_tag if clan_tag else '',
                                       self.shortcut)
        self.width = sample['width'] * self.scale
        self.height = sample['height'] * self.scale
        self._make_backdrop(sample['images'][0]['path'])
        self.backdrop.filterType = GUI.Simple.eFilterType.LINEAR
        self.captions = {}
        self.styled_layers = {}
        self.styled_plate = _PLATE_TEXTURE_ROOT + 'plate-' + style
        self.action_rect = design.get('action')
        self.styled_design = design
        self.result_design = None
        self.button_state = None
        self.whisper_slant = (0.0, 0.0, 0.0, 0.0)
        if self.action_rect is not None:
            self.whisper_slant = tuple(float(value) / self.action_rect[2]
                                       for value in design.get('actionSlant', self.whisper_slant))
        for layer in sample['images'][1:]:
            component = GUI.Simple(layer['path'])
            self._set_pixel_layout(component)
            component.materialFX = GUI.Simple.eMaterialFX.BLEND
            component.filterType = GUI.Simple.eFilterType.LINEAR
            self._place_styled_layer(component, layer)
        for label in sample['labels']:
            role = label['role']
            caption = _BannerText(label, self.scale)
            self.captions[role] = caption
            self.backdrop.addChild(caption.component, role)
            if label['clan']:
                clan_label = dict(label, text=label['clan'], size=label['clanSize'],
                                  color=0xA29B8C, align='left', bold=label['clanBold'])
                clan = _BannerText(clan_label, self.scale)
                clan.width *= 0.42
                clan.set_text(label['clan'])
                gap = 6 * self.scale
                caption.width -= clan.text_width + gap
                caption.set_text(label['text'])
                if label['align'] == 'center':
                    clan.x += (caption.width - caption.text_width) / 2.0
                clan.x += caption.text_width + gap
                self.captions['clanTag'] = clan
                self.backdrop.addChild(clan.component, 'clanTag')
        if self.action_rect is not None:
            self.whisper = self.styled_layers['whisper'][0]
            self.captions['whisperHotkey'].component.visible = bool(self.shortcut)
            left, top, width, height = self.action_rect
            top_left, bottom_left, top_right, bottom_right = design.get('actionSlant', (0, 0, 0, 0))
            left_padding = max(top_left, bottom_left) + 6
            right_padding = max(top_right, bottom_right) + 6
            self.result_design = dict(design, message=(left + left_padding, top,
                                                       width - left_padding - right_padding, height))

    def _place_styled_layer(self, component, layer):
        role = layer['role']
        is_new = role not in self.styled_layers
        if not is_new:
            component.textureName = layer['path']
        component.size = (layer['width'] * self.scale, layer['height'] * self.scale)
        self.styled_layers[role] = (component, layer['x'] * self.scale, layer['y'] * self.scale)
        if is_new:
            self.backdrop.addChild(component, role)

    def _make_backdrop(self, texture):
        self.backdrop = GUI.Simple(texture)
        self._set_pixel_layout(self.backdrop)
        self.backdrop.materialFX = GUI.Simple.eMaterialFX.BLEND
        self.backdrop.size = (self.width, self.height)
        if abs(self.backdrop.width - self.width) > 1.0 or abs(self.backdrop.height - self.height) > 1.0:
            raise ValueError('The game did not apply the notification plate dimensions')

    @staticmethod
    def _set_pixel_layout(component):
        setPixMode(component)
        component.horizontalAnchor = GUI.Simple.eHAnchor.LEFT
        component.verticalAnchor = GUI.Simple.eVAnchor.TOP

    def move(self, position, visible_fraction, stack_offset=0.0):
        screen_width, screen_height = GUI.screenResolution()
        resting_x = (position[0] + 1.0) * screen_width / 2.0
        resting_x = max(0.0, min(resting_x, screen_width - self.width))
        hidden_x = -self.width - 2.0
        x = round(hidden_x + (resting_x - hidden_x) * visible_fraction)
        y = (1.0 - position[1]) * screen_height / 2.0 + stack_offset
        y = round(max(0.0, min(y, screen_height - self.height)))
        if self.placement == 'top-center':
            x = round((screen_width - self.width) / 2.0)
            top = max(_TOP_BANNER_MIN_TOP, screen_height * _TOP_BANNER_INSET)
            resting_y = min(top + stack_offset, screen_height - self.height)
            hidden_y = -self.height - 2.0
            y = round(hidden_y + (resting_y - hidden_y) * visible_fraction)
        self.backdrop.position = (x, y, 0.3)
        if self.styled:
            for role, (component, left, top) in self.styled_layers.items():
                component.position = (round(x + left), round(y + top), 0.2 if role == 'art' else 0.1)
            for caption in self.captions.values():
                caption.place(x, y)
            if self.action_rect is not None and self.whisper_action is not None:
                left, top, width, height = (value * self.scale for value in self.action_rect)
                self.whisper_bounds = (x + left, y + top, x + left + width, y + top + height)
            return
        text_x = x + round(self.text_inset)
        name_top, rule_top, status_top = _classic_text_rows(self.height, self.name_height,
                                                           self.status.size[1], self.scale)
        text_y = y + name_top
        self.name.position = (text_x, text_y, 0.1)
        if self.clan is not None:
            self.clan.position = (text_x + self.clan_offset,
                                  text_y + round((self.name_height - self.clan_height) / 2.0), 0.1)
        self.status.position = (text_x, y + status_top, 0.1)
        self.rule.position = (text_x, y + rule_top, 0.1)
        self.profile.position = (x + round(14.0 * self.scale),
                                 y + round((self.height - self.profile.size[1]) / 2.0), 0.1)
        if self.whisper is not None:
            button_x = x + self.width - self.whisper_width
            button_y = y
            self.whisper.position = (button_x, button_y, 0.1)
            center_x = button_x + (self.whisper_width + _ACTION_SLANT * self.scale) / 2.0
            keycap_y = y + round(self.height * 0.58)
            self.keycap.position = (round(center_x - self.keycap_width / 2.0), keycap_y, 0.05)
            self.whisper_hint.position = (round(center_x - self.hint_width / 2.0),
                                          keycap_y + round((self.keycap_height - self.hint_height) / 2.0), 0.0)
            self.whisper_bounds = (button_x, button_y,
                                   button_x + self.whisper_width, button_y + self.whisper_height)

    def show(self):
        GUI.addRoot(self.backdrop)

    def _update_action(self, hovered):
        state = self.whisper_action.state
        show_hint = bool(self.shortcut) and state == 'ready'
        if not self.styled:
            self.whisper.textureName = _whisper_texture(state, hovered)
            self.keycap.visible = self.whisper_hint.visible = show_hint
            return
        presentation = (state, hovered)
        if self.button_state == presentation:
            return
        self.button_state = presentation
        result = state in ('sent', 'failed')
        self.backdrop.textureName = self.styled_plate + '-' + (state if result else 'online') + '.png'
        design = self.result_design if result else self.styled_design
        layer = _styled_caption_image(design, 'message', 'whisper', state, '#F1EADB', 'center',
                                      hovered and state == 'ready')
        self._place_styled_layer(self.whisper, layer)
        self.captions['whisperHotkey'].component.visible = show_hint

    def update_position(self, position, now, stack_offset):
        frame_delta = max(0.0, now - self.frame_time)
        self.frame_time = now
        if self.whisper_action is not None:
            hovered = _whisper_under_cursor() is self
            self._update_action(hovered)
            if hovered:
                self.expires_at += frame_delta
        self.entry_elapsed = min(_ENTER_DURATION,
                                 self.entry_elapsed + min(frame_delta, _MAX_ENTRY_STEP))
        enter = self.entry_elapsed / _ENTER_DURATION
        exit_progress = min(1.0, max(0.0, 1.0 - (self.expires_at - now) / _EXIT_DURATION))
        ease_in = 1.0 - (1.0 - enter) ** 3
        ease_out = exit_progress ** 2
        self.move(position, ease_in * (1.0 - ease_out), stack_offset)

    def hide(self):
        if self.paused_at is not None:
            return
        GUI.delRoot(self.backdrop)

    def pause(self, now):
        if self.paused_at is not None:
            return
        self.hide()
        self.paused_at = now
        self.stop_sound()

    def stop_sound(self):
        if self.sound is not None:
            try:
                self.sound.stop()
            except Exception:
                _log('notification chime could not be stopped')
                traceback.print_exc()

    def resume(self, now):
        if self.paused_at is None:
            return
        self.show()
        self.expires_at += now - self.paused_at
        self.frame_time = now
        self.paused_at = None


def _log(message):
    print('%s %s' % (_PREFIX, message))


def _whisper_input_popups():
    if not BigWorld.isWindowVisible():
        return ()
    if _settings_open:
        return (_preview_popup,) if _preview_popup is not None else ()
    if _enabled and _visible_popups and not BattleReplay.isPlaying() and _visible_scene() in ('hangar', 'battle'):
        return _visible_popups
    return ()


def _whisper_under_cursor():
    popups = _whisper_input_popups()
    if not popups:
        return None
    cursor = GUI.mcursor()
    if not cursor.active or not cursor.visible:
        return None
    width, height = GUI.screenResolution()
    cursor_x, cursor_y = cursor.position
    x = (cursor_x + 1.0) * width / 2.0
    y = (1.0 - cursor_y) * height / 2.0
    now = BigWorld.time()
    for popup in reversed(popups):
        if popup.whisper_action is None or popup.whisper_bounds is None or popup.paused_at is not None or now >= popup.expires_at:
            continue
        if popup.whisper_action.state != 'ready':
            continue
        left, top, right, bottom = popup.whisper_bounds
        if y < top or y > bottom or bottom <= top:
            continue
        progress = (y - top) / (bottom - top)
        lt, lb, rt, rb = getattr(popup, 'whisper_slant', _CLASSIC_ACTION_INSETS)
        width = right - left
        left_edge = left + (lt + (lb - lt) * progress) * width
        right_edge = right - (rt + (rb - rt) * progress) * width
        if left_edge <= x <= right_edge:
            return popup
    return None


def _handle_key_event(event):
    global _pressed_whisper, _pressed_whisper_key
    key = event.key
    if key == _pressed_whisper_key:
        if not event.isKeyDown():
            _pressed_whisper_key = None
        return True
    if key in _settings_capture_keys:
        if not event.isKeyDown():
            _settings_capture_keys.discard(key)
            return True
        if event.isRepeatedEvent():
            return True
        _settings_capture_keys.discard(key)
    if _settings_capture is not None and not event.isMouseButton() and event.isKeyDown():
        # Consume captured input before the stock Settings controls receive it.
        _settings_capture_keys.add(key)
        _settings_capture.capture_native_key(event)
        return True
    if _settings_open:
        binding = _preview_popup.preview_binding if _preview_popup is not None else None
    else:
        binding = _whisper_hotkey
    if binding is not None and key == binding[0] and event.isKeyDown():
        modifiers = set(name for name, keys in _MODIFIER_KEYS.items()
                        if any(BigWorld.isKeyDown(modifier) for modifier in keys))
        if modifiers == binding[1]:
            now = BigWorld.time()
            for popup in reversed(_whisper_input_popups()):
                if popup.whisper_action is not None and popup.paused_at is None and now < popup.expires_at:
                    if popup.whisper_action.state != 'ready':
                        break
                    _pressed_whisper_key = key
                    popup.whisper_action.handleMouseClickEvent(popup.whisper)
                    popup.expires_at = max(popup.expires_at, now + 2.0)
                    return True
    if key == Keys.KEY_LEFTMOUSE:
        try:
            if event.isKeyDown():
                _pressed_whisper = _whisper_under_cursor()
                if _pressed_whisper is not None:
                    return True
            elif _pressed_whisper is not None:
                pressed = _pressed_whisper
                _pressed_whisper = None
                if _whisper_under_cursor() is pressed:
                    pressed.whisper_action.handleMouseClickEvent(pressed.whisper)
                    pressed.expires_at = max(pressed.expires_at, BigWorld.time() + 2.0)
                return True
        except Exception:
            _pressed_whisper = None
            _log('whisper input handler failed')
            traceback.print_exc()
    return _original_handle_key_event(event)


def _visible_scene():
    if _settings_open:
        return 'other'
    app_loader = ServicesLocator.appLoader
    space_id = app_loader.getSpaceID()
    if space_id == GuiGlobalSpaceID.LOBBY:
        hangar = ServicesLocator.hangarSpace
        if (app_loader.getAppStateID(APP_NAME_SPACE.SF_LOBBY) == ApplicationStateID.INITIALIZED
                and hangar.spaceInited and not hangar.spaceLoading()
                and not Waiting.isVisible()):
            return 'hangar'
    elif space_id == GuiGlobalSpaceID.BATTLE:
        if (app_loader.getAppStateID(APP_NAME_SPACE.SF_BATTLE) == ApplicationStateID.INITIALIZED
                and not Waiting.isVisible()):
            return 'battle'
    return 'other'


def _on_status_updated(user):
    if not _enabled:
        return
    try:
        _presence.update(user, BigWorld.time())
        if not _features['presence_alerts']:
            _presence.pending.clear()
    except Exception:
        _log('status handler failed')
        traceback.print_exc()


def _on_roster_loaded(tags):
    global _roster_received
    if USER_TAG.FRIEND in tags:
        _roster_received = True
        if _enabled:
            _presence.roster_loaded(BigWorld.time())


def _on_membership_changed(action, user, *unused):
    if _enabled and user is not None:
        _presence.update_membership(action, user)


def _subscribe_to_user_events(*unused):
    _register_ui()
    events = g_messengerEvents.users
    events.onUsersListReceived += _on_roster_loaded
    events.onUserStatusUpdated += _on_status_updated
    events.onUserActionReceived += _on_membership_changed


def _on_plugin_connected(proto_type, *unused):
    if proto_type == PROTO_TYPE.XMPP:
        _subscribe_to_user_events()


def _on_disconnected(*unused):
    global _roster_received, _pressed_whisper, _pressed_whisper_key
    _roster_received = False
    _pressed_whisper = None
    _pressed_whisper_key = None
    _presence.reset()
    _hide_popups(stop_sound=True)
    _hide_preview()


def _on_plugin_disconnected(proto_type, *unused):
    if proto_type == PROTO_TYPE.XMPP:
        _on_disconnected()


def _hide_popups(stop_sound=False):
    while _visible_popups:
        popup = _visible_popups.pop()
        if stop_sound:
            popup.stop_sound()
        popup.hide()


def _on_gui_space_left(_space_id):
    _hide_popups()
    _hide_preview()


def _register_battle_component(page, component, alias):
    global _battle_page_ref
    result = _original_register_component(page, component, alias)
    if alias in _BATTLE_ANCHOR_COMPONENTS:
        _battle_page_ref = weakref.ref(page)
    return result


def _hud_bounds(display):
    if display is None or not display.visible:
        return None
    stage = getattr(display, 'stage', None)
    if stage is None or stage.stageWidth <= 0 or stage.stageHeight <= 0:
        return None
    rect = display.getBounds(stage)
    if rect.width > 0 and rect.height > 0:
        return rect, float(stage.stageWidth), float(stage.stageHeight)
    return None


def _clip_position(x, y, width, height):
    return (2.0 * x / width - 1.0, 1.0 - 2.0 * y / height, 0.0)


def _battle_popup_anchor():
    page = _battle_page_ref() if _battle_page_ref is not None else None
    if page is None:
        return _BATTLE_FALLBACK_POSITION, 'screen'
    if not page.isGuiVisible():
        return None, 'hud-hidden'

    panel = page.getComponent('playersPanel')
    if panel is not None and getattr(panel, '_mode', None) not in (
            PLAYERS_PANEL_STATE.NONE, PLAYERS_PANEL_STATE.HIDDEN):
        left = getattr(panel.flashObject, 'listLeft', None)
        geometry = _hud_bounds(left)
        if geometry is not None:
            rect, width, height = geometry
            scale = height / 1080.0
            top = rect.y + rect.height + 12.0 * scale
            if 0.0 <= top <= height - _PLATE_HEIGHT * scale:
                return _clip_position(width * _BATTLE_LEFT_INSET, top, width, height), 'left-team-panel'

    chat = page.getComponent('battleMessenger')
    if chat is not None:
        flash = chat.flashObject
        geometry = _hud_bounds(flash)
        input_geometry = _hud_bounds(getattr(flash, 'messageInputField', None))
        if geometry is not None and input_geometry is not None:
            rect, width, height = geometry
            scale = height / 1080.0
            x = rect.x + rect.width + 12.0 * scale
            y = input_geometry[0].y - _PLATE_HEIGHT * scale
            if 0.0 <= x <= width * 0.5 and 0.0 <= y <= height - _PLATE_HEIGHT * scale:
                return _clip_position(x, y, width, height), 'chat-side'

    damage = page.getComponent('damagePanel')
    if damage is not None:
        geometry = _hud_bounds(damage.flashObject)
        if geometry is not None:
            rect, width, height = geometry
            scale = height / 1080.0
            y = rect.y - _PLATE_HEIGHT * scale
            if 0.0 <= y <= height - _PLATE_HEIGHT * scale:
                return _clip_position(width * _BATTLE_LEFT_INSET, y, width, height), 'vehicle-panel'
    return _BATTLE_FALLBACK_POSITION, 'screen'


def _clan_tag(user):
    return (getattr(user.getClanInfo(), 'abbrev', '') or '') if user is not None else ''


def _show_preview(online, style, shortcut, size=None):
    global _preview_popup
    if not _settings_open or not BigWorld.isWindowVisible():
        return
    name, clan = _preview_identity()
    _hide_preview()
    popup = NotificationPlate(name, online, BigWorld.time(), clan_tag=clan, preview=True, style=style,
                              shortcut=shortcut, banner_size=size)
    popup.move(_HANGAR_POSITION, 0.0)
    popup.show()
    _preview_popup = popup


def _hide_preview():
    global _preview_popup
    if _preview_popup is not None:
        popup, _preview_popup = _preview_popup, None
        popup.hide()


def _update_preview(now):
    popup = _preview_popup
    if popup is None:
        return
    if not BigWorld.isWindowVisible():
        popup.pause(now)
        return
    popup.resume(now)
    if now >= popup.expires_at:
        _hide_preview()
        return
    popup.update_position(_HANGAR_POSITION, now, 0.0)


def _show_notification(name, online, scene, now, position, anchor, friend_key=None):
    whisper_to = friend_key if online and not BattleReplay.isPlaying() else None
    clan_tag = ''
    if friend_key is not None:
        user = _presence.users_storage.getUser(friend_key[0], PROTO_TYPE.XMPP, friend_key[1])
        clan_tag = _clan_tag(user)
    popup = NotificationPlate(name, online, now, whisper_to, clan_tag)
    popup.move(position, 0.0)
    popup.show()
    _visible_popups.append(popup)
    _log('notification shown: scene=%s anchor=%s state=%s' %
         (scene, anchor, 'online' if online else 'offline'))
    try:
        popup.sound = SoundGroups.g_instance.getSound2D(_NOTIFICATION_CHIME)
        if popup.sound is None:
            _log('notification chime unavailable: %s' % _NOTIFICATION_CHIME)
        else:
            popup.sound.play()
            _log('notification chime started: %s (%s)' %
                 (_NOTIFICATION_CHIME, 'playing' if popup.sound.isPlaying else 'pending'))
    except Exception:
        _log('notification chime failed')
        traceback.print_exc()


def _layout_notifications(scene, position, now):
    if not _visible_popups:
        return

    screen_height = GUI.screenResolution()[1]
    first = _visible_popups[-1]
    gap = round(6.0 * first.scale)
    height = sum(popup.height for popup in _visible_popups) + gap * (len(_visible_popups) - 1)
    top = (1.0 - position[1]) * screen_height / 2.0
    if scene == 'hangar':
        top -= first.height / 2.0
    top = max(0.0, min(top, screen_height - height))
    stack_position = (position[0], 1.0 - 2.0 * top / screen_height, position[2])
    offset = 0.0
    for popup in reversed(_visible_popups):
        popup.update_position(stack_position, now, offset)
        offset += popup.height + gap


def _tick():
    global _callback, _scene, _test_notification_pending
    try:
        now = BigWorld.time()
        _update_preview(now)
        if _battle_friends is not None and _battle_friends.view is not None:
            if not BattleReplay.isPlaying():
                _battle_friends.safe('battle HUD', _battle_friends.update, _battle_friends.view,
                                     _enabled, None, _settings_open)
            elif _replay_friend_sample:
                replay = BattleReplay.g_replayCtrl
                _battle_friends.safe('replay HUD', _battle_friends.update, _battle_friends.view,
                                     _enabled, replay, _settings_open or replay.isTimeWarpInProgress)
        if not _enabled:
            return
        scene = _visible_scene()
        if scene in ('hangar', 'battle'):
            _presence.initialize(now)
        if scene != _scene:
            _hide_popups()
            _scene = scene
            _log('scene=%s' % scene)
        if not BigWorld.isWindowVisible():
            for popup in _visible_popups:
                popup.pause(now)
            return
        if _ui is not None and _ui.welcomes.displayed():
            _hide_popups()
            return
        for popup in _visible_popups[:]:
            popup.resume(now)
            if now >= popup.expires_at:
                popup.hide()
                _visible_popups.remove(popup)
        if scene in ('hangar', 'battle') and (
                _visible_popups or _presence.pending or _test_notification_pending):
            position, anchor = (_battle_popup_anchor() if scene == 'battle'
                                else (_HANGAR_POSITION, 'hangar'))
            if position is None:
                _hide_popups()
            else:
                limit = _stack_limit()
                while len(_visible_popups) < limit and _presence.pending:
                    (friend_key, _), (name, online) = _presence.pending.popitem(last=False)
                    _show_notification(name, online, scene, now, position, anchor, friend_key)
                if _test_notification_pending and len(_visible_popups) < limit:
                    _test_notification_pending = False
                    _show_notification(_whisper_strings()['sample_notification'], True, scene, now, position, anchor)
                _layout_notifications(scene, position, now)
    except Exception:
        _log('display check failed')
        traceback.print_exc()
    finally:
        delay = 1.0 / 60.0 if _preview_popup is not None else (0.05 if _settings_open else 0.5)
        if _battle_friends is not None and _battle_friends.view is not None:
            delay = min(delay, 0.1)
        if _visible_popups:
            now = BigWorld.time()
            for popup in _visible_popups:
                if popup.paused_at is not None:
                    continue
                remaining = popup.expires_at - now
                if popup.entry_elapsed < _ENTER_DURATION or remaining <= _EXIT_DURATION:
                    delay = min(delay, 1.0 / 60.0)
                else:
                    delay = max(0.01, min(delay, remaining - _EXIT_DURATION))
                if popup.whisper_action is not None:
                    delay = min(delay, 0.05)
        _callback = BigWorld.callback(delay, _tick)


def _install_battle_pm():
    global _uninstall_battle_pm
    if _uninstall_battle_pm is not None:
        return
    try:
        from gui.mods import tankmate_battle_pm
    except ImportError:
        return
    try:
        page = _battle_page_ref() if _battle_page_ref is not None else None
        view = page.getComponent('battleMessenger') if page is not None else None
        _uninstall_battle_pm = tankmate_battle_pm.install(_xmpp.get, BattleReplay.isPlaying, _log, view)
    except Exception:
        _log('could not initialize battle private messaging')
        traceback.print_exc()


def _remove_battle_pm():
    global _uninstall_battle_pm
    if _uninstall_battle_pm is not None:
        uninstall, _uninstall_battle_pm = _uninstall_battle_pm, None
        uninstall()


def _friend_accounts():
    if not _roster_received:
        return ()
    return {user.getID() for user in _presence.users_storage.getList(FriendsFindCriteria()) if user.getID()}


def _install_battle_friends():
    global _battle_friends
    try:
        from gui.mods.tankmate_battle_friends import BattleFriends
    except ImportError:
        return
    try:
        _battle_friends = BattleFriends(BigWorld.time, _friend_accounts, getPlayerDatabaseID,
                                        _battle_friend_strings, lambda: _features, _log, _xvm_installed)
    except Exception:
        _log('could not initialize battle friend highlights')
        traceback.print_exc()


def _set_enabled(enabled):
    global _enabled
    if _enabled == enabled:
        return
    _enabled = enabled
    _presence.reset()
    if enabled:
        if _roster_received:
            _presence.roster_loaded(BigWorld.time())
        _install_battle_pm()
        if _ui is not None:
            _register_welcome()
    else:
        _hide_popups(stop_sound=True)
        _remove_battle_pm()


def init():
    global _callback, _original_register_component, _original_handle_key_event
    _load_settings()
    _install_battle_friends()
    if _enabled:
        _install_battle_pm()
    _original_handle_key_event = game.handleKeyEvent
    game.handleKeyEvent = _handle_key_event
    _original_register_component = SharedPage._onRegisterFlashComponent
    SharedPage._onRegisterFlashComponent = _register_battle_component
    _subscribe_to_user_events()
    g_messengerEvents.onPluginConnected += _on_plugin_connected
    g_messengerEvents.onPluginDisconnected += _on_plugin_disconnected
    g_playerEvents.onDisconnected += _on_disconnected
    g_playerEvents.onAccountShowGUI += _subscribe_to_user_events
    ServicesLocator.appLoader.onGUISpaceLeft += _on_gui_space_left
    _callback = BigWorld.callback(0.5, _tick)
    _log('loaded')


def fini():
    global _ui, _battle_friends
    global _battle_page_ref, _callback, _scene, _pressed_whisper
    _remove_battle_pm()
    if _battle_friends is not None:
        _battle_friends.close()
        _battle_friends = None
    if _ui is not None:
        _ui.welcomes.unregister('tankmate')
        _ui.settings.unregister(_MODS_SETTINGS_LINK)
        _ui = None
    if game.handleKeyEvent is _handle_key_event:
        game.handleKeyEvent = _original_handle_key_event
    _pressed_whisper = None
    if SharedPage._onRegisterFlashComponent is _register_battle_component:
        SharedPage._onRegisterFlashComponent = _original_register_component
    _battle_page_ref = None
    events = g_messengerEvents.users
    events.onUsersListReceived -= _on_roster_loaded
    events.onUserStatusUpdated -= _on_status_updated
    events.onUserActionReceived -= _on_membership_changed
    g_messengerEvents.onPluginConnected -= _on_plugin_connected
    g_messengerEvents.onPluginDisconnected -= _on_plugin_disconnected
    g_playerEvents.onDisconnected -= _on_disconnected
    g_playerEvents.onAccountShowGUI -= _subscribe_to_user_events
    ServicesLocator.appLoader.onGUISpaceLeft -= _on_gui_space_left
    if _callback is not None:
        BigWorld.cancelCallback(_callback)
        _callback = None
    _on_disconnected()
    _scene = None
