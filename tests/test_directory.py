import unittest

from src.canaerospace import DataType
from src.canaerospace.directory import default_directory, IdentifierDirectory
from src.canaerospace.identifier_distribution.flight_controls import get_flight_controls_parameters
from src.canaerospace.identifier_distribution.flight_state import get_flight_state_data_parameters


class TestDirectory(unittest.TestCase):

    def setUp(self):
        self.default_dir: IdentifierDirectory = default_directory()

    def test_default_directory_contains_basic_params(self):
        basic = ['pitch', 'yaw', 'roll']  # NON CANAS parameter names
        for p in basic:
            self.assertIsNotNone(self.default_dir.by_name(p))
            self.assertIsInstance(self.default_dir.by_name(p).can_id, int)
            self.assertEqual(self.default_dir.by_name(p).data_type, DataType.FLOAT)

    def test_default_directory_invalid_param(self):
        self.assertIsNone(self.default_dir.by_name_safe('i-do-not-exist'))
        with self.assertRaises(KeyError):
            self.default_dir.by_name('i-do-not-exist')

    def test_rejects_duplicate(self):
        with self.assertRaises(ValueError):
            self.default_dir.add(self.default_dir.by_name('pitch'))


class TestSectionDirectories(unittest.TestCase):

    def setUp(self):
        self.default_dir: IdentifierDirectory = default_directory()
        self.sections = {
            '5.1': get_flight_state_data_parameters(),
            '5.2': get_flight_controls_parameters(),
        }
        self.expected = {
            '5.1': ['body_long_accel', 'body_lat_accel', 'delete-me-at-the-end'],  # @TODO Complete with all parameters from CANAS 17 5.1
            '5.2': ['roll_control_position', 'lateral_stick_trim_position_command', 'delete-me-at-the-end'],  # @TODO Complete with all parameters from CANAS 17 5.2
        }

    def test_sections(self):
        for k in self.sections.keys():
            expected = self.expected.get(k, None)
            self.assertIsNotNone(expected)
            for p in expected:
                self.assertIn(p, map(lambda x: x['name'], self.sections[k]))  # Convert the sections from objects to array of strings and see if p exists in it


if __name__ == '__main__':
    unittest.main()
