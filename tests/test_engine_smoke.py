from __future__ import annotations

import sys
import unittest

from touchmousepy.config import Settings
from touchmousepy.engine import InputEngine
from touchmousepy.resources import application_icon


@unittest.skipUnless(sys.platform == "win32", "Requires Windows")
class EngineSmokeTests(unittest.TestCase):
    def test_native_engine_starts_and_stops_cleanly(self):
        events = []
        engine = InputEngine(Settings(active=False), lambda event, payload: events.append((event, payload)))
        engine.start()
        try:
            self.assertIsNotNone(engine._hwnd)
            self.assertTrue(engine._mouse_hook)
            self.assertTrue(engine._keyboard_hook)
            self.assertTrue(application_icon().is_file())
            self.assertTrue(engine._tray_icon)
            self.assertTrue(engine._owns_tray_icon)
        finally:
            engine.stop()
        self.assertFalse(engine._thread.is_alive())
        self.assertFalse([event for event in events if event[0] == "error"])


if __name__ == "__main__":
    unittest.main()
