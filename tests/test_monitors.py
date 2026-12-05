from __future__ import annotations

import unittest

from touchmousepy.monitors import Monitor, ordered_monitors


class MonitorGeometryTests(unittest.TestCase):
    def setUp(self):
        self.left = Monitor(1, r"\\.\DISPLAY2", (-1920, 0, 0, 1080), (-1920, 0, 0, 1040))
        self.right = Monitor(2, r"\\.\DISPLAY1", (0, 0, 2560, 1440), (0, 0, 2560, 1400), True)

    def test_contains_and_clamp_negative_origin(self):
        self.assertTrue(self.left.contains(-1, 1079))
        self.assertFalse(self.left.contains(0, 0))
        self.assertEqual(self.left.clamp(50, -30), (-1, 0))
        self.assertEqual(self.left.clamp(-5000, 5000), (-1920, 1079))

    def test_center_uses_work_area(self):
        self.assertEqual(self.left.center, (-960, 520))
        self.assertEqual(self.right.center, (1280, 700))

    def test_saved_order_new_monitors_and_exclusions(self):
        vertical = Monitor(3, r"\\.\DISPLAY3", (0, -1080, 1920, 0), (0, -1080, 1920, 0))
        monitors = [self.right, vertical, self.left]
        ordered = ordered_monitors(monitors, [self.left.name, self.right.name], [])
        self.assertEqual([m.name for m in ordered], [self.left.name, self.right.name, vertical.name])
        ordered = ordered_monitors(monitors, [], [self.right.name])
        self.assertNotIn(self.right.name, [m.name for m in ordered])


if __name__ == "__main__":
    unittest.main()
