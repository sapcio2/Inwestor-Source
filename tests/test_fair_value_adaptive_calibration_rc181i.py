import unittest
from app.backend.fair_value import _adaptive_sector_target_rc181i

class T(unittest.TestCase):
    def test_downward_sector_calibration_is_partial(self):
        target, convergence = _adaptive_sector_target_rc181i(15.9, 10.6, 5)
        self.assertAlmostEqual(convergence, 0.55)
        self.assertGreater(target, 10.6)
        self.assertLess(target, 15.9)

    def test_upward_sector_calibration_is_partial(self):
        target, convergence = _adaptive_sector_target_rc181i(8.66, 18.0, 4)
        self.assertAlmostEqual(convergence, 0.55)
        self.assertGreater(target, 8.66)
        self.assertLess(target, 18.0)

    def test_history_controls_convergence(self):
        _, c0 = _adaptive_sector_target_rc181i(10.0, 20.0, 0)
        _, c2 = _adaptive_sector_target_rc181i(10.0, 20.0, 2)
        _, c4 = _adaptive_sector_target_rc181i(10.0, 20.0, 4)
        self.assertLess(c0, c2)
        self.assertLess(c2, c4)
