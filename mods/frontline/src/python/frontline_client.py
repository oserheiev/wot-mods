"""Translate native minimap data and store Frontline settings."""

import json
import os
from collections import namedtuple


_PRESETS = (50, 100, 150)
Settings = namedtuple('Settings', 'distance enabled')


def _read_config(path):
    for candidate in (path, path + '.bak'):
        try:
            with open(candidate, 'rb') as stream:
                config = json.load(stream)
            if isinstance(config, dict):
                return config
        except (IOError, ValueError):
            pass
    return {}


def read_settings(path):
    config = _read_config(path)
    distance = config.get('check_distance')
    return Settings(int(distance) if distance in _PRESETS else 50, config.get('enabled') is not False)


def write_settings(path, value):
    if value.distance not in _PRESETS or not isinstance(value.enabled, bool):
        return False
    settings = _read_config(path)
    settings.update(check_distance=int(value.distance), enabled=value.enabled)
    _write_config(path, settings)
    return True


def welcome_acknowledged(path):
    return _read_config(path).get('welcome_read') is True


def acknowledge_welcome(path):
    settings = _read_config(path)
    settings['welcome_read'] = True
    _write_config(path, settings)
    return True


def _write_config(path, settings):
    directory = os.path.dirname(os.path.abspath(path))
    if not os.path.isdir(directory):
        os.makedirs(directory)
    temporary, backup = path + '.tmp', path + '.bak'
    try:
        with open(temporary, 'wb') as stream:
            stream.write((json.dumps(settings, indent=2) + '\n').encode('utf-8'))
        had_original = os.path.isfile(path)
        if had_original:
            if os.path.isfile(backup):
                os.remove(backup)
            os.rename(path, backup)
        try:
            os.rename(temporary, path)
        except OSError:
            if had_original:
                os.rename(backup, path)
            raise
        if os.path.isfile(backup):
            try:
                os.remove(backup)
            except OSError:
                pass
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)


def read_positions(roster, entries, team, attached_id, attached_position, live_locations, matrix_position):
    allies, spotted, living = {}, {}, set()
    for vehicle in roster:
        if not vehicle.isAlive():
            continue
        vehicle_id = vehicle.vehicleID
        is_ally = vehicle.team == team
        if not is_ally:
            living.add(vehicle_id)
        if is_ally and vehicle_id == attached_id and attached_position is not None:
            allies[vehicle_id] = attached_position
            continue
        entry = entries.get(vehicle_id)
        if entry is None or not entry.isActive() or entry.getLocation() not in live_locations:
            continue
        matrix = entry.getMatrix()
        if matrix is not None:
            (allies if is_ally else spotted)[vehicle_id] = matrix_position(matrix)
    return allies, spotted, living


def world_position(vector):
    return vector[0], vector[2]


def create_payload(bounds, segments, regions=()):
    (left, bottom), (right, top) = bounds
    width, height = float(right - left), float(top - bottom)

    def project(x, z):
        return [(x - left) / width, (top - z) / height]

    lines = [[style, project(*a), project(*b)] for style, a, b in segments]
    fills = [[team] + [project(*point) for point in polygon] for team, polygon in regions]
    return lines, fills
