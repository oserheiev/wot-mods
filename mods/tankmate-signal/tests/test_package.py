import json
from pathlib import Path
import struct
import tempfile
import unittest
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from tools.verify_package import (
    ASSETS, BANNER_ART, BANNER_RESULT_DIMENSIONS, BANNER_STYLES, BANNER_TEXT_NAMES, BANNER_TEXT_SIZES, BATTLE_FRIEND_LABELS,
    BATTLE_FRIEND_MOVIES, BATTLE_UI, LABELS, MANIFEST,
    SETTINGS_UI, TEXTURES, WELCOME_UI, verify_package,
)


SCALEFORM_ASSETS = Path(__file__).resolve().parents[1] / "assets" / "scaleform"
BANNER_DIMENSIONS = {
    f'{TEXTURES}plate-{style["id"]}-{state}.png': style[state]["size"]
    for style in json.loads(BANNER_STYLES.read_bytes())["styles"]
    if style["id"] != "classic"
    for state in ("online", "offline", "passive")
}


class PackageTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.package = Path(directory.name) / "tankmate-signal.wotmod"

    def write_package(self, compression=ZIP_STORED, missing=None, invalid_welcome=False, wrong_dimensions=None,
                      changed_artwork=None):
        source_assets = {
            SETTINGS_UI: SCALEFORM_ASSETS / "settings-window.swf",
            WELCOME_UI: SCALEFORM_ASSETS / "welcome-dialog.swf",
            BATTLE_UI: SCALEFORM_ASSETS / "battle-messenger.swf",
            TEXTURES + BANNER_STYLES.name: BANNER_STYLES,
            TEXTURES + LABELS.name: LABELS,
            TEXTURES + BATTLE_FRIEND_LABELS.name: BATTLE_FRIEND_LABELS,
            TEXTURES + "battle-vehicle-markers.build.json": SCALEFORM_ASSETS / "battle-vehicle-markers.build.json",
            **{name: SCALEFORM_ASSETS / (stem + ".swf")
               for name, (stem, _, _) in BATTLE_FRIEND_MOVIES.items()},
        }
        caption_sizes = {stem: [72, 26, 20] for stem in sorted(BANNER_TEXT_NAMES)}
        with ZipFile(self.package, "w", compression=compression, compresslevel=0) as archive:
            archive.writestr(MANIFEST, "<root><id>local.friendpresence.probe</id>"
                             "<name>Tankmate Signal</name><version>1.2.3</version></root>")
            for name, signature in ASSETS.items():
                if name == missing:
                    continue
                content = signature
                if name in BANNER_DIMENSIONS:
                    content = (BANNER_ART / Path(name).name).read_bytes()
                    if name == wrong_dimensions:
                        content = content[:16] + struct.pack(">I", BANNER_DIMENSIONS[name][0]) + content[20:]
                    if name == changed_artwork:
                        content += b"modified artwork"
                elif name in BANNER_RESULT_DIMENSIONS:
                    width, height = BANNER_RESULT_DIMENSIONS[name]
                    png_width = width - 1 if name == wrong_dimensions else width
                    content += struct.pack(">I4sII", 13, b"IHDR", png_width, height)
                elif name == BANNER_TEXT_SIZES:
                    content = json.dumps(caption_sizes)
                elif (stem := Path(name).stem) in caption_sizes:
                    width, height, _ = caption_sizes[stem]
                    png_width = width - 1 if name == wrong_dimensions else width
                    content += struct.pack(">I4sIIBB", 13, b"IHDR", png_width, height, 8, 6)
                elif name in source_assets and not (name == WELCOME_UI and invalid_welcome):
                    content = source_assets[name].read_bytes()
                archive.writestr(name, content)

    def test_accepts_expected_stored_package(self):
        self.write_package()
        self.assertEqual(verify_package(self.package), "1.2.3")

    def test_rejects_compression_even_when_deflate_level_is_zero(self):
        self.write_package(compression=ZIP_DEFLATED)
        with self.assertRaisesRegex(ValueError, "stored ZIP entry"):
            verify_package(self.package)

    def test_ships_no_movie_under_another_mods_marker_path(self):
        # XVM ships this path, and the client drops a whole package on a shared file.
        self.assertNotIn("res/gui/flash/battleVehicleMarkersApp.swf", ASSETS)
        self.assertIn("res/gui/flash/tankmateVehicleMarkers.swf", ASSETS)
        self.assertIn(TEXTURES + "battle-vehicle-markers.build.json", ASSETS)

    def test_rejects_missing_assets(self):
        self.write_package(missing=next(iter(ASSETS)))
        with self.assertRaisesRegex(ValueError, "Archive entries"):
            verify_package(self.package)

    def test_requires_localized_banner_captions(self):
        self.write_package(missing=TEXTURES + "text-uk-online-9bc178.png")
        with self.assertRaisesRegex(ValueError, "Archive entries"):
            verify_package(self.package)

    def test_requires_hover_caption_in_the_style_palette(self):
        self.write_package(missing=TEXTURES + "text-uk-ready-bold-ffffff.png")
        with self.assertRaisesRegex(ValueError, "Archive entries"):
            verify_package(self.package)

    def test_requires_caption_dimensions_to_match_the_manifest(self):
        stem = "text-uk-offline-bold-ed735e"
        self.write_package(wrong_dimensions=TEXTURES + stem + ".png")
        with self.assertRaisesRegex(ValueError, "Invalid RGBA banner text texture for " + stem):
            verify_package(self.package)

    def test_rejects_invalid_welcome_movie(self):
        self.write_package(invalid_welcome=True)
        with self.assertRaisesRegex(ValueError, 'Invalid welcome UI'):
            verify_package(self.package)

    def test_rejects_banner_texture_at_the_wrong_resolution(self):
        self.write_package(wrong_dimensions=TEXTURES + "plate-21-passive.png")
        with self.assertRaisesRegex(ValueError, "Invalid 2x banner texture dimensions"):
            verify_package(self.package)

    def test_rejects_banner_artwork_replaced_with_a_different_texture(self):
        self.write_package(changed_artwork=TEXTURES + "plate-31-online.png")
        with self.assertRaisesRegex(ValueError, "Packaged banner artwork differs from source"):
            verify_package(self.package)

    def test_rejects_inconsistent_local_compression_header(self):
        self.write_package()
        with self.package.open("r+b") as stream:
            stream.seek(8)
            stream.write(b"\x08\x00")
        with self.assertRaisesRegex(ValueError, "stored ZIP entry"):
            verify_package(self.package)
