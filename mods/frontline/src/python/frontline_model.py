"""Nearest-tank geometry and battle-local contact history."""

from collections import namedtuple


_EPSILON = 1e-6
Frame = namedtuple('Frame', 'segments regions')
_EMPTY_FRAME = Frame((), ())


def _separating_plane(site, other):
    x, z = site
    ox, oz = other
    dx, dz = ox - x, oz - z
    return dx, dz, (dx * (x + ox) + dz * (z + oz)) * 0.5


def _side(plane, point):
    dx, dz, threshold = plane
    return dx * point[0] + dz * point[1] - threshold


def _clip(polygon, plane):
    clipped = []
    start = polygon[-1]
    start_side = _side(plane, start)
    for end in polygon:
        end_side = _side(plane, end)
        if (start_side < 0 < end_side) or (end_side < 0 < start_side):
            ratio = start_side / (start_side - end_side)
            clipped.append((start[0] + ratio * (end[0] - start[0]),
                            start[1] + ratio * (end[1] - start[1])))
        if end_side <= 0:
            clipped.append(end)
        start, start_side = end, end_side
    return clipped


def _region(rectangle, site, all_sites):
    polygon = rectangle
    for other in all_sites:
        if other != site:
            polygon = _clip(polygon, _separating_plane(site, other))
            if len(polygon) < 3:
                return ()
    return tuple(polygon)


def _frontline(bounds, allies, remembered, spotted):
    allied_sites = sorted(set(allies.values()))
    enemy_sites = dict.fromkeys(remembered.values(), 'last-known')
    enemy_sites.update(dict.fromkeys(spotted.values(), 'current'))
    for site in allied_sites:
        enemy_sites.pop(site, None)
    if not allied_sites or not enemy_sites:
        return _EMPTY_FRAME
    enemies = sorted(enemy_sites)
    all_sites = allied_sites + enemies
    (left, bottom), (right, top) = bounds
    rectangle = ((left, bottom), (right, bottom), (right, top), (left, top))
    segments, regions = [], []
    for ally in allied_sites:
        polygon = _region(rectangle, ally, all_sites)
        if not polygon:
            continue
        regions.append(('ally', polygon))
        for enemy in enemies:
            plane = _separating_plane(ally, enemy)
            for start, end in zip(polygon, polygon[1:] + polygon[:1]):
                if start != end and abs(_side(plane, start)) <= _EPSILON and abs(_side(plane, end)) <= _EPSILON:
                    segments.append((enemy_sites[enemy], start, end))
    for enemy in enemies:
        polygon = _region(rectangle, enemy, all_sites)
        if polygon:
            regions.append(('enemy', polygon))
    return Frame(tuple(segments), tuple(regions)) if segments else _EMPTY_FRAME


class Frontline(object):
    def __init__(self, bounds):
        self._bounds = bounds
        self._positions = {}
        self._has_contact = False
        self._last_line = ()

    def update(self, allies, spotted, living_enemies, distance):
        spotted = dict((key, value) for key, value in spotted.items() if key in living_enemies)
        self._has_contact = self._has_contact or bool(spotted)
        if not living_enemies:
            self._positions.clear()
            self._last_line = ()
            return _EMPTY_FRAME

        radius_squared = distance * distance
        remembered = {}
        for enemy, position in self._positions.items():
            if enemy in spotted or enemy not in living_enemies:
                continue
            x, z = position
            if all((ax - x) ** 2 + (az - z) ** 2 > radius_squared for ax, az in allies.values()):
                remembered[enemy] = position
        self._positions = remembered.copy()
        self._positions.update(spotted)

        if not self._has_contact:
            return _EMPTY_FRAME
        frame = _frontline(self._bounds, allies, remembered, spotted)
        if frame.segments:
            self._last_line = frame.segments
            return frame
        return Frame(tuple(('outline', start, end) for _, start, end in self._last_line), ())
