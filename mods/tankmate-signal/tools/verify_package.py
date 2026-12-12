"""Check a built Tankmate Signal archive before installing or distributing it."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from xml.etree import ElementTree
from zipfile import BadZipFile, ZIP_STORED, ZipFile
import zlib


MODULE = "res/scripts/client/gui/mods/mod_tankmate_signal.pyc"
SETTINGS_UI = "res/gui/flash/tankmateSettings.swf"
WELCOME_UI = "res/gui/flash/tankmateWelcome.swf"
BATTLE_UI = "res/gui/flash/battleMessenger.swf"
BATTLE_PM_MODULE = "res/scripts/client/gui/mods/tankmate_battle_pm.pyc"
BATTLE_FRIEND_MODULE = "res/scripts/client/gui/mods/tankmate_battle_friends.pyc"
BATTLE_FRIEND_MOVIES = {
    "res/gui/flash/playersPanel.swf": ("battle-roster", ("BattleRosterList",), (b"tintTankmateFriends",)),
    "res/gui/flash/tankmateVehicleMarkers.swf": (
        "battle-vehicle-markers", ("BattleHealthBar", "BattleVehicleMarker"),
        (b"setTankmateFriendColor", b"setTankmateHealthFilter")),
}
TEXTURES = "res/gui/maps/icons/tankmate_signal/"
BANNER_TEXT_SIZES = TEXTURES + "banner-text-sizes.json"
ASSETS = {
    MODULE: b"\x03\xf3\r\n",  # Python 2.7 bytecode magic
    SETTINGS_UI: b"CWS",
    WELCOME_UI: b"CWS",
    BATTLE_UI: b"CWS",
    BATTLE_PM_MODULE: b"\x03\xf3\r\n",
    BATTLE_FRIEND_MODULE: b"\x03\xf3\r\n",
    **dict.fromkeys(BATTLE_FRIEND_MOVIES, b"CWS"),
    "res/scripts/client/gui/mods/tankmate_mod_ui.pyc": b"\x03\xf3\r\n",
    TEXTURES + "welcome-labels.json": b"{",
    TEXTURES + "banner-styles.json": b"{",
    TEXTURES + "battle-friend-labels.json": b"{",
    "res/system/fonts/tankmate_banner.font": b"<tankmate_banner.font>",
    "res/system/fonts/tankmate_banner_bold.font": b"<tankmate_banner_bold.font>",
    BANNER_TEXT_SIZES: b"{",
    TEXTURES + "battle-vehicle-markers.build.json": b"{",
    TEXTURES + "plate.png": b"\x89PNG\r\n\x1a\n",
    TEXTURES + "profile-online.png": b"\x89PNG\r\n\x1a\n",
    TEXTURES + "profile-offline.png": b"\x89PNG\r\n\x1a\n",
    TEXTURES + "shortcut-keycap.png": b"\x89PNG\r\n\x1a\n",
    TEXTURES + "status-rule.png": b"\x89PNG\r\n\x1a\n",
    TEXTURES + "status-labels.json": b"{",
    TEXTURES + "whisper-labels.json": b"{",
}
ROOT = Path(__file__).resolve().parents[1]
BANNER_ART = ROOT / "assets" / "banners"
LABELS = ROOT / "src" / "translations" / "status-labels.json"
BANNER_STYLES = ROOT / "src" / "translations" / "banner-styles.json"
BATTLE_FRIEND_LABELS = ROOT / "src" / "translations" / "battle-friend-labels.json"
SETTINGS_UI_METADATA = ROOT / "assets" / "scaleform" / "settings-window.build.json"
SETTINGS_UI_SOURCE = ROOT / "src" / "scaleform" / "SettingsWindowUI.mods.as"
BATTLE_UI_METADATA = ROOT / "assets" / "scaleform" / "battle-messenger.build.json"
BATTLE_UI_SOURCE = ROOT / "src" / "scaleform" / "BattleMessengerUI.mods.as"
_ACTION_LABELS = ("ready", "sent", "failed", "pending", "unavailable")


def _banner_caption_variants(styles):
    variants = set()
    for style in styles:
        typography = style.get("typography", {})
        for state in ("online", "offline", "passive"):
            layout = style[state]
            name, default_color = ("offline", "#E16D5D") if state == "offline" else ("online", "#9CC280")
            color = layout.get("statusColor") or layout.get("stateColor") or default_color
            suffix = "-caps" if layout.get("statusCaps") else "-bold" if typography.get("statusBold") else ""
            if font := typography.get("statusFont"):
                suffix += "-" + font.lower()
            variants.add(f"{name}{suffix}-{color[1:].lower()}")

        action = style["online"]
        color = (action.get("messageColor") or "#F1EADB")[1:].lower()
        suffix = "-caps" if action.get("messageCaps") else "-bold" if typography.get("messageBold") else ""
        variants.update(f"{name}{suffix}-{color}" for name in _ACTION_LABELS)
        hover = "ffffff" if int(color, 16) >= 0x404040 else "52402a"
        variants.add(f"ready{suffix}-{hover}")
    return variants


_banner_dimensions = {}
BANNER_RESULT_DIMENSIONS = {}
BANNER_TEXT_NAMES = set()
_styles = [style for style in json.loads(BANNER_STYLES.read_bytes())["styles"] if style["id"] != "classic"]
_caption_variants = sorted(_banner_caption_variants(_styles))
for _style in _styles:
    for _state in ("online", "offline", "passive"):
        _asset = f'{TEXTURES}plate-{_style["id"]}-{_state}.png'
        ASSETS[_asset] = b"\x89PNG\r\n\x1a\n"
        _banner_dimensions[_asset] = tuple(2 * value for value in _style[_state]["size"])
    for _state in ("sent", "failed"):
        _asset = f'{TEXTURES}plate-{_style["id"]}-{_state}.png'
        ASSETS[_asset] = b"\x89PNG\r\n\x1a\n"
        BANNER_RESULT_DIMENSIONS[_asset] = tuple(2 * value for value in _style["online"]["size"])
for _locale in json.loads(LABELS.read_text(encoding="utf-8")):
    for _state in ("online", "offline"):
        ASSETS[f"{TEXTURES}status-{_locale}-{_state}.png"] = b"\x89PNG\r\n\x1a\n"
    for _state in ("ready", "ready-hover", "sent", "failed", "pending", "unavailable"):
        ASSETS[f"{TEXTURES}whisper-{_locale}-{_state}.png"] = b"\x89PNG\r\n\x1a\n"
    for _variant in _caption_variants:
        _stem = f"text-{_locale}-{_variant}"
        BANNER_TEXT_NAMES.add(_stem)
        ASSETS[f"{TEXTURES}{_stem}.png"] = b"\x89PNG\r\n\x1a\n"
MANIFEST = "meta.xml"


def verify_banner_text(archive):
    sizes = json.loads(archive.read(BANNER_TEXT_SIZES))
    if not isinstance(sizes, dict) or sizes.keys() != BANNER_TEXT_NAMES:
        raise ValueError("Banner text sizes must include every localized caption")
    for stem, dimensions in sizes.items():
        if (not isinstance(dimensions, list) or len(dimensions) != 3
                or any(type(value) is not int or value <= 0 for value in dimensions)
                or dimensions[2] > dimensions[1]):
            raise ValueError("Invalid banner text size for " + stem)
        dimensions = dimensions[:2]
        with archive.open(f"{TEXTURES}{stem}.png") as texture:
            texture.seek(8)
            length, chunk, width, height, depth, color = struct.unpack(">I4sIIBB", texture.read(18))
        if length != 13 or chunk != b"IHDR" or [width, height] != dimensions or (depth, color) != (8, 6):
            raise ValueError("Invalid RGBA banner text texture for " + stem)


def verify_package(path):
    with Path(path).open("rb") as stream, ZipFile(stream) as archive:
        entries = archive.infolist()
        expected = {MANIFEST, *ASSETS}
        if len(entries) != len(expected) or set(archive.namelist()) != expected:
            raise ValueError("Archive entries differ from the expected package contents")

        for entry in entries:
            stream.seek(entry.header_offset)
            signature, _, flags, method = struct.unpack("<4sHHH", stream.read(10))
            if signature != b"PK\x03\x04" or flags or entry.flag_bits:
                raise ValueError("Unsupported ZIP header for " + entry.filename)
            if method != ZIP_STORED or entry.compress_type != ZIP_STORED:
                raise ValueError("WoT requires a stored ZIP entry for " + entry.filename)
            if not entry.file_size or entry.compress_size != entry.file_size:
                raise ValueError("Invalid stored ZIP size for " + entry.filename)

        invalid = archive.testzip()
        if invalid is not None:
            raise ValueError("CRC check failed for " + invalid)
        for name, magic in ASSETS.items():
            with archive.open(name) as asset:
                if asset.read(len(magic)) != magic:
                    raise ValueError("Unexpected file signature for " + name)
        for catalog in (BANNER_STYLES, LABELS, BATTLE_FRIEND_LABELS):
            if archive.read(TEXTURES + catalog.name) != catalog.read_bytes():
                raise ValueError("Packaged catalog differs from source: " + catalog.name)
        metadata = "battle-vehicle-markers.build.json"
        if archive.read(TEXTURES + metadata) != (ROOT / "assets" / "scaleform" / metadata).read_bytes():
            raise ValueError("Packaged marker movie metadata differs from source")
        for name, dimensions in {**_banner_dimensions, **BANNER_RESULT_DIMENSIONS}.items():
            texture = archive.read(name)
            length, chunk, width, height = struct.unpack_from(">I4sII", texture, 8)
            if length != 13 or chunk != b"IHDR" or (width, height) != dimensions:
                raise ValueError("Invalid 2x banner texture dimensions for " + name)
            if name in _banner_dimensions and texture != (BANNER_ART / Path(name).name).read_bytes():
                raise ValueError("Packaged banner artwork differs from source: " + name)
        verify_banner_text(archive)
        settings_ui = archive.read(SETTINGS_UI)
        try:
            body = zlib.decompress(settings_ui[8:])
            size = struct.unpack("<I", settings_ui[4:8])[0]
        except (zlib.error, struct.error):
            raise ValueError("Invalid Settings UI SWF")
        if len(body) + 8 != size or not all(name in body for name in (
                b"as_setTankmateSettings", b"tankmate.signal", b"tankmateMods",
                b"as_setFrontlineSettings", b"frontline.settings", b"banner_style", b"bannerStyleLabels",
                b"featureOptions", b"onTankmateFeature")):
            raise ValueError("Settings UI does not provide the mod settings bridge")
        metadata = json.loads(SETTINGS_UI_METADATA.read_text(encoding="utf-8"))
        if hashlib.sha256(settings_ui).hexdigest() != metadata["asset_sha256"]:
            raise ValueError("Settings UI checksum differs from its build metadata")
        extension = SETTINGS_UI_SOURCE.read_text(encoding="utf-8").encode("utf-8")
        if hashlib.sha256(extension).hexdigest() != metadata["extension_sha256"]:
            raise ValueError("Settings UI movie must be rebuilt from the current source")
        welcome = archive.read(WELCOME_UI)
        try:
            body = zlib.decompress(welcome[8:])
            size = struct.unpack("<I", welcome[4:8])[0]
        except (zlib.error, struct.error):
            raise ValueError("Invalid welcome UI SWF")
        if len(body) + 8 != size or not all(name in body for name in (
                b"TankmateWelcomeUI", b"as_setTankmateWelcome", b"contactBanner", b"bannerFont",
                b"tankmateBack", b"nextLabel", b"onBtnClick")):
            raise ValueError("Welcome UI does not provide the two-page native welcome")

        battle = archive.read(BATTLE_UI)
        try:
            body = zlib.decompress(battle[8:])
            size = struct.unpack("<I", battle[4:8])[0]
        except (zlib.error, struct.error):
            raise ValueError("Invalid battle messenger SWF")
        if len(body) + 8 != size or not all(name in body for name in (
                b"battleMessengerUI", b"as_setTankmateConversations", b"as_openTankmatePicker",
                b"as_updateTankmateFriendNotice", b"as_tintTankmateMinimap")):
            raise ValueError("Battle messenger does not provide the private chat and battle friend bridges")
        metadata = json.loads(BATTLE_UI_METADATA.read_text(encoding="utf-8"))
        if hashlib.sha256(battle).hexdigest() != metadata["asset_sha256"]:
            raise ValueError("Battle messenger checksum differs from its build metadata")
        extension = BATTLE_UI_SOURCE.read_text(encoding="utf-8").encode("utf-8")
        if hashlib.sha256(extension).hexdigest() != metadata["extension_sha256"]:
            raise ValueError("Battle messenger movie must be rebuilt from the current source")

        for entry, (asset, sources, linkages) in BATTLE_FRIEND_MOVIES.items():
            movie = archive.read(entry)
            metadata = json.loads((ROOT / "assets" / "scaleform" / (asset + ".build.json")).read_bytes())
            source_dir = ROOT / "src" / "scaleform"
            extension = "\n".join((source_dir / (source + ".mods.as")).read_text(encoding="utf-8")
                                  for source in sources).encode("utf-8")
            if hashlib.sha256(movie).hexdigest() != metadata["asset_sha256"]:
                raise ValueError("Battle friend movie checksum differs from its build metadata: " + entry)
            if hashlib.sha256(extension).hexdigest() != metadata["extension_sha256"]:
                raise ValueError("Battle friend movie must be rebuilt from the current source: " + entry)
            body = zlib.decompress(movie[8:])
            if len(body) + 8 != struct.unpack("<I", movie[4:8])[0] or any(name not in body for name in linkages):
                raise ValueError("Invalid battle friend movie bridge: " + entry)

        manifest = ElementTree.fromstring(archive.read(MANIFEST))
        version = manifest.findtext("version", default="")
        if (manifest.tag != "root" or manifest.findtext("id") != "local.friendpresence.probe"
                or manifest.findtext("name") != "Tankmate Signal"
                or not re.fullmatch(r"\d+\.\d+\.\d+", version)):
            raise ValueError("Invalid Tankmate Signal manifest")
        return version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--release-version", help="Check the expected version and release settings")
    args = parser.parse_args()
    try:
        version = verify_package(args.package)
        if args.release_version is not None:
            if version != args.release_version:
                raise ValueError(f"Package version {version} does not match {args.release_version}")
            source = (ROOT / "src" / "python" / "mod_tankmate_signal.py").read_text(encoding="utf-8")
            if "_SHOW_TEST_NOTIFICATION = False" not in source.splitlines():
                raise ValueError("Disable the test notification before building a release")
    except (OSError, ValueError, BadZipFile, ElementTree.ParseError, struct.error) as error:
        parser.exit(1, f"Package verification failed: {error}\n")
    print(f"Verified Tankmate Signal {version} ({args.package})")


if __name__ == "__main__":
    main()
