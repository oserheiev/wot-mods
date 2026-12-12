"""Rebuild the native battle messenger extension with the installed client."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
ROOT_CLASS = 'battleMessengerUI'
IMPORTS = (
    'flash.display.DisplayObject', 'flash.display.DisplayObjectContainer', 'flash.display.GradientType',
    'flash.display.Graphics', 'flash.display.InteractiveObject',
    'flash.display.Sprite', 'flash.events.Event',
    'flash.events.FocusEvent', 'flash.events.MouseEvent', 'flash.text.TextField', 'flash.text.TextFieldType',
    'flash.filters.ColorMatrixFilter', 'flash.geom.Matrix', 'flash.geom.Point', 'flash.geom.Rectangle',
    'flash.text.TextFormat', 'flash.utils.Dictionary',
    'net.wg.gui.battle.views.BaseBattlePage',
    'net.wg.gui.battle.views.minimap.components.entries.vehicle.VehicleMinimapEntry',
    'net.wg.gui.battle.views.battleMessenger.BattleMessage',
    'net.wg.gui.battle.views.battleMessenger.VO.BattleMessengerReceiverVO',
    'net.wg.gui.battle.views.battleMessenger.VO.BattleMessengerSettingsVO',
    'net.wg.data.constants.generated.BATTLE_MESSAGES_CONSTS',
    'net.wg.infrastructure.events.FocusRequestEvent',
)


def extract_movies(game_root, work):
    remaining = {'battleMessenger.swf', 'battle.swf'}
    for package in sorted((game_root / 'res' / 'packages').glob('gui*.pkg')):
        with ZipFile(package) as archive:
            for name in tuple(remaining):
                try:
                    movie = archive.read('gui/flash/' + name)
                except KeyError:
                    continue
                (work / name).write_bytes(movie)
                remaining.remove(name)
    if remaining:
        raise ValueError('Missing client movies: ' + ', '.join(sorted(remaining)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game-root', type=Path, required=True)
    parser.add_argument('--ffdec', type=Path, required=True)
    parser.add_argument('--java', default='java')
    args = parser.parse_args()
    ffdec = args.ffdec.resolve()
    extension = (ROOT / 'src' / 'scaleform' / 'BattleMessengerUI.mods.as').read_text(encoding='utf-8')
    target = ROOT / 'assets' / 'scaleform' / 'battle-messenger.swf'
    with tempfile.TemporaryDirectory(prefix='tankmate-battle-') as temporary:
        work = Path(temporary)
        extract_movies(args.game_root, work)
        base = work / 'battleMessenger.swf'
        battle = work / 'battle.swf'
        subprocess.run([args.java, '-jar', str(ffdec / 'ffdec-cli.jar'), '-selectclass', ROOT_CLASS,
                        '-export', 'script', str(work / 'source'), str(base)], check=True)
        source = work / 'source' / 'scripts' / (ROOT_CLASS + '.as')
        text = source.read_text(encoding='utf-8')
        opening = '   import net.wg.gui.battle.views.battleMessenger.BattleMessenger;'
        end = text.rfind('   }')
        if opening not in text or end < 0 or 'extends BattleMessenger' not in text:
            raise ValueError('Native messenger root changed. Inspect the client before rebuilding.')
        imports = '\n'.join('   import ' + name + ';' for name in IMPORTS)
        text = (text[:end] + extension + '\n' + text[end:]).replace(opening, opening + '\n' + imports)
        source.write_text(text, encoding='utf-8')
        subprocess.run([args.java, '-cp', str(ffdec / 'ffdec.jar') + ';' + str(ffdec / 'lib' / '*'),
                        str(ROOT / 'tools' / 'CompileScaleformUi.java'), str(base), str(battle), str(source),
                        str(ffdec / 'flashlib' / 'playerglobal32_0.swc'), str(target), ROOT_CLASS], check=True)
        metadata = {'base_swf_sha256': hashlib.sha256(base.read_bytes()).hexdigest(),
                    'battle_swf_sha256': hashlib.sha256(battle.read_bytes()).hexdigest(),
                    'extension_sha256': hashlib.sha256(extension.encode('utf-8')).hexdigest(),
                    'asset_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'compiler': 'FFDec 26.5.0'}
        target.with_suffix('.build.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
