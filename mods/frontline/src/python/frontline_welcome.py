"""Supply the localized description for the static battle minimap preview."""

from gui.mods.frontline_labels import get_labels


def build_payload():
    labels = get_labels()
    return {'title': 'Frontline', 'intro': labels['intro'], 'gotIt': labels['gotIt'],
            'mapImage': 'gui/maps/icons/frontline/prokhorovka-battle.png',
            'description': [labels['battleValue']],
            'legend': [labels[key] for key in ('legendCurrent', 'legendLastKnown', 'legendOutline')]}
