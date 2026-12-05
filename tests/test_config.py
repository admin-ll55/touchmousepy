from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from touchmousepy import config


class SettingsTests(unittest.TestCase):
    def test_defaults_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            settings = config.Settings(multi_mouse=True, switch_hotkey="ctrl+alt+m")
            settings.keyboard_assignments["keyboard"] = {"mode": "window", "mouse": ""}
            with patch.object(config, "CONFIG_DIR", Path(directory)), patch.object(config, "CONFIG_PATH", path):
                config.save_settings(settings)
                loaded = config.load_settings()
            self.assertEqual(loaded, settings)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["switch_hotkey"], "ctrl+alt+m")

    def test_corrupt_file_returns_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text("{broken", encoding="utf-8")
            with patch.object(config, "CONFIG_PATH", path):
                self.assertEqual(config.load_settings(), config.Settings())

    def test_unknown_keys_are_ignored(self):
        settings = config.Settings.from_dict({"active": False, "future_setting": 42})
        self.assertFalse(settings.active)
        self.assertFalse(hasattr(settings, "future_setting"))


class HotkeyTests(unittest.TestCase):
    def test_default_shortcuts(self):
        switch = config.parse_hotkey("Alt+Q")
        toggle = config.parse_hotkey("alt+shift+t")
        self.assertEqual((switch.modifiers, switch.text), (config.w.MOD_ALT, "alt+q"))
        self.assertEqual(toggle.modifiers, config.w.MOD_ALT | config.w.MOD_SHIFT)

    def test_modifier_canonical_order(self):
        hotkey = config.parse_hotkey("win+shift+ctrl+f12")
        self.assertEqual(hotkey.text, "ctrl+shift+win+f12")
        self.assertEqual(hotkey.vk, 0x7B)

    def test_none_disables_shortcut(self):
        self.assertIsNone(config.parse_hotkey("none"))
        self.assertIsNone(config.parse_hotkey(""))

    def test_invalid_shortcut(self):
        with self.assertRaises(ValueError):
            config.parse_hotkey("alt+notakey")
        with self.assertRaises(ValueError):
            config.parse_hotkey("q+t")


if __name__ == "__main__":
    unittest.main()
