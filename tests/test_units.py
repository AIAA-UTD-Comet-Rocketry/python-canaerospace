import unittest

from src.canaerospace.units import unit_map


class TestUnits(unittest.TestCase):

    def setUp(self):
        self.units = unit_map

    def test_units_contains_basic(self):
        expected = ['norm', 'grams', 'gravity']
        for e in expected:
            self.assertIn(e, self.units)


if __name__ == '__main__':
    unittest.main()
