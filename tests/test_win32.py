from __future__ import annotations

import ctypes as C
import unittest

from touchmousepy import win32 as w


class Win32BindingTests(unittest.TestCase):
    def test_touch_pen_and_mouse_signatures(self):
        self.assertTrue(w.is_touch_extra_info(0xFF515780))
        self.assertTrue(w.is_touch_extra_info(0xFF5157A5))
        self.assertFalse(w.is_touch_extra_info(0xFF515700))  # pen
        self.assertFalse(w.is_touch_extra_info(0))
        self.assertFalse(w.is_touch_extra_info(w.INJECTED_SIGNATURE))

    def test_input_structure_has_native_alignment(self):
        # SendInput fails unless INPUT is exactly the native size.
        expected = 40 if C.sizeof(C.c_void_p) == 8 else 28
        self.assertEqual(C.sizeof(w.INPUT), expected)

    def test_monitor_clamping_uses_native_rects(self):
        rect = w.RECT(-10, -20, 100, 200)
        self.assertEqual(w.rect_tuple(rect), (-10, -20, 100, 200))


if __name__ == "__main__":
    unittest.main()
