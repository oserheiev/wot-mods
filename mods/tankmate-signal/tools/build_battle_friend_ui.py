"""Rebuild the Random Battle team list and vehicle marker extensions."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
MARKER = 'net.wg.gui.battle.views.vehicleMarkers.VehicleMarker'
HEALTH_BAR = 'net.wg.gui.battle.views.vehicleMarkers.HealthBar'
ROSTER_LISTS = ('PlayerPanelListLeftUI', 'PlayerPanelListRightUI')
ROSTER_IMPORTS = (
    'flash.geom.ColorTransform',
    'flash.text.TextField',
    'flash.utils.Dictionary',
    'net.wg.gui.battle.components.stats.playersPanel.list.BasePlayersPanelListItem',
    'net.wg.gui.battle.random.views.stats.components.playersPanel.interfaces.IPlayersPanelListItemHolder',
)


def extract_movies(game_root, work, names):
    remaining = set(names)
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


def add_members(source, fragment, imports):
    index = source.index('{') + 1
    declarations = ''.join('\n   import ' + name + ';' for name in imports if 'import ' + name + ';' not in source)
    source = source[:index] + declarations + source[index:]
    end = source.rfind('   }')
    return source[:end] + fragment + '\n' + source[end:]


def inject_marker_color(source):
    stock_assignment = 'this.vehicleIcon.transform.colorTransform = this.vmManager.getTransform(this._markerSchemeName);'
    stock_type_icon = 'this.vmManager.drawWithCenterAlign(_loc1_,this.marker.vehicleTypeIcon.graphics,true,false,0,V_TYPE_ICON_Y);'
    for stock, call in ((stock_assignment, 'applyTankmateFriendColor'), (stock_type_icon, 'applyTankmateFriendTypeIcon')):
        if source.count(stock) != 1:
            raise ValueError('Stock vehicle marker method changed: ' + call)
        source = source.replace(stock, stock + '\n         this.' + call + '();')
    return source


def inject_health_color(source):
    stock_assignment = 'this.healthBar = progressBar;'
    if source.count(stock_assignment) != 1:
        raise ValueError('Stock progress bar creation changed')
    return source.replace(stock_assignment, stock_assignment + '\n'
                          '            this.tankmateHealthBarFilters = null;\n'
                          '            this.applyTankmateHealthFilter();')


def compile_movie(work, java, ffdec, stock, target_name, extensions):
    original = work / stock
    dependency = work / 'battle.swf'
    working_movie = original
    fragments = {}
    for index, (name, fragment_name, imports) in enumerate(extensions):
        source_dir = work / ('export-' + name.rsplit('.', 1)[-1])
        subprocess.run([java, '-jar', str(ffdec / 'ffdec-cli.jar'), '-selectclass', name,
                        '-export', 'script', str(source_dir), str(working_movie)], check=True)
        path = (source_dir / 'scripts').joinpath(*name.split('.')).with_suffix('.as')
        fragment = fragments[fragment_name] = (ROOT / 'src' / 'scaleform' / fragment_name).read_text(encoding='utf-8')
        source = add_members(path.read_text(encoding='utf-8'), fragment, imports)
        if name == MARKER:
            source = inject_marker_color(source)
        elif name == HEALTH_BAR:
            source = inject_health_color(source)
        path.write_text(source, encoding='utf-8')
        compiled = work / ('compiled-%s-%d.swf' % (target_name, index))
        subprocess.run([java, '-cp', str(ffdec / 'ffdec.jar') + ';' + str(ffdec / 'lib' / '*'),
                        str(ROOT / 'tools' / 'CompileScaleformUi.java'), str(working_movie), str(dependency),
                        str(path), str(ffdec / 'flashlib' / 'playerglobal32_0.swc'),
                        str(compiled), name], check=True)
        working_movie = compiled
    target = ROOT / 'assets' / 'scaleform' / target_name
    target.write_bytes(working_movie.read_bytes())
    metadata = {'stock': stock, 'base_swf_sha256': hashlib.sha256(original.read_bytes()).hexdigest(),
                'battle_swf_sha256': hashlib.sha256(dependency.read_bytes()).hexdigest(),
                'extension_sha256': hashlib.sha256('\n'.join(fragments.values()).encode('utf-8')).hexdigest(),
                'asset_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'compiler': 'FFDec 26.5.0'}
    target.with_suffix('.build.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game-root', type=Path, required=True)
    parser.add_argument('--ffdec', type=Path, required=True)
    parser.add_argument('--java', default='java')
    args = parser.parse_args()
    ffdec = args.ffdec.resolve()
    with tempfile.TemporaryDirectory(prefix='tankmate-friends-') as temporary:
        work = Path(temporary)
        extract_movies(args.game_root, work, ('playersPanel.swf', 'battle.swf', 'battleVehicleMarkersApp.swf'))
        compile_movie(work, args.java, ffdec, 'playersPanel.swf', 'battle-roster.swf',
                      tuple((name, 'BattleRosterList.mods.as', ROSTER_IMPORTS) for name in ROSTER_LISTS))
        compile_movie(work, args.java, ffdec, 'battleVehicleMarkersApp.swf', 'battle-vehicle-markers.swf',
                      ((HEALTH_BAR, 'BattleHealthBar.mods.as', ('flash.filters.ColorMatrixFilter',)),
                       (MARKER, 'BattleVehicleMarker.mods.as', ('flash.filters.ColorMatrixFilter',))))


if __name__ == '__main__':
    main()
