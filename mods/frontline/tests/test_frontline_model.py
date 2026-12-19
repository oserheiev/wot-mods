import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src' / 'python'))

from frontline_model import Frontline


MAP = ((0, 0), (400, 400))


class FrontlineTests(unittest.TestCase):
    def test_fill_regions_meet_at_the_same_boundary_as_the_line(self):
        state = Frontline(MAP)
        frame = state.update({1: (50, 200)}, {2: (250, 200)}, {2}, 50)
        regions = {team: set(points) for team, points in frame.regions}
        self.assertEqual(regions['ally'], {(0, 0), (150, 0), (150, 400), (0, 400)})
        self.assertEqual(regions['enemy'], {(150, 0), (400, 0), (400, 400), (150, 400)})
        self.assertEqual(set(frame.segments[0][1:]), regions['ally'] & regions['enemy'])

    def test_fallback_keeps_the_outline_and_clears_the_fill(self):
        state = Frontline(MAP)
        state.update({1: (50, 200)}, {2: (250, 200)}, {2, 3}, 50)
        frame = state.update({1: (240, 200)}, {}, {2, 3}, 50)
        self.assertEqual(frame.segments[0][0], 'outline')
        self.assertEqual(frame.regions, ())

    def test_nothing_is_drawn_before_first_contact(self):
        state = Frontline(MAP)
        self.assertEqual(state.update({1: (20, 200)}, {}, {2}, 50).segments, ())

    def test_known_and_current_enemy_positions_use_distinct_styles(self):
        state = Frontline(MAP)
        allies = {1: (50, 200)}
        state.update(allies, {2: (250, 50), 3: (250, 350)}, {2, 3}, 50)
        line = state.update(allies, {3: (250, 350)}, {2, 3}, 50).segments
        self.assertEqual({segment[0] for segment in line}, {'current', 'last-known'})

    def test_brief_pass_permanently_retires_old_position(self):
        state = Frontline(MAP)
        allies = {1: (50, 200)}
        state.update(allies, {2: (250, 200)}, {2, 3}, 100)
        self.assertEqual(state.update(allies, {}, {2, 3}, 100).segments[0][0], 'last-known')
        checked = state.update({1: (150, 200)}, {}, {2, 3}, 100).segments
        self.assertEqual(checked[0][0], 'outline')
        self.assertEqual(state.update(allies, {}, {2, 3}, 100).segments, checked)

    def test_fresh_sighting_replaces_the_old_position(self):
        state = Frontline(MAP)
        allies = {1: (50, 200)}
        state.update(allies, {2: (250, 200)}, {2}, 50)
        state.update({1: (240, 200)}, {}, {2}, 50)
        line = state.update(allies, {2: (350, 200)}, {2}, 50).segments
        self.assertEqual(line[0][0], 'current')
        self.assertEqual(set(line[0][1:]), {(200, 0), (200, 400)})

    def test_never_spotted_enemy_keeps_only_the_previous_outline(self):
        state = Frontline(MAP)
        allies = {1: (50, 200)}
        line = state.update(allies, {2: (350, 200)}, {2, 3}, 50).segments
        expected = tuple(('outline', start, end) for _, start, end in line)
        self.assertEqual(state.update(allies, {}, {3}, 50).segments, expected)
        self.assertEqual(state.update(allies, {}, set(), 50).segments, ())

    def test_large_distance_never_discards_a_current_contact(self):
        state = Frontline(MAP)
        frame = state.update({1: (50, 200)}, {2: (100, 200)}, {2}, 150)
        self.assertEqual(frame.segments[0][0], 'current')
