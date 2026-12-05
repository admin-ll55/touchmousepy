"""Persistent application settings and global-hotkey parsing."""
from __future__ import annotations

import copy
import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass, field, fields, replace
from pathlib import Path

from . import win32 as w

APP_NAME = "Touch Mouse Py"
CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home())) / "TouchMousePy"
CONFIG_PATH = CONFIG_DIR / "config.json"
LOG_PATH = CONFIG_DIR / "touchmousepy.log"


@dataclass
class Settings:
    active: bool = True
    confine_mouse: bool = False
    move_windows_to_interaction: bool = False
    separate_mouse_touch: bool = True
    return_focus_after_touch: bool = True
    touch_unless_same_monitor: bool = True
    instant_focus_after_touch: bool = False
    multi_mouse: bool = False
    multi_mouse_return_focus: bool = True
    multi_mouse_unless_same_monitor: bool = False
    hide_inactive_pointers: bool = True
    multi_keyboard: bool = False
    switch_hotkey: str = "alt+q"
    toggle_hotkey: str = "alt+shift+t"
    run_at_startup: bool = False
    start_minimized: bool = False
    monitor_order: list[str] = field(default_factory=list)
    excluded_monitors: list[str] = field(default_factory=list)
    # Keyboard device path -> {mode: mouse|window|none, mouse: device path}
    keyboard_assignments: dict[str, dict] = field(default_factory=dict)
    # Mouse device path -> Windows display device name (for example \\.\DISPLAY2)
    mouse_monitors: dict[str, str] = field(default_factory=dict)

    def copy(self) -> "Settings":
        return copy.deepcopy(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Settings":
        known = {f.name: f for f in fields(cls)}
        values = {}
        for key, definition in known.items():
            if key in data:
                values[key] = data[key]
        # Ensure mutable fields always have the expected type even after a
        # partially edited configuration file.
        result = cls(**values)
        if not isinstance(result.monitor_order, list):
            result.monitor_order = []
        if not isinstance(result.excluded_monitors, list):
            result.excluded_monitors = []
        if not isinstance(result.keyboard_assignments, dict):
            result.keyboard_assignments = {}
        if not isinstance(result.mouse_monitors, dict):
            result.mouse_monitors = {}
        return result


def load_settings() -> Settings:
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return Settings.from_dict(data)
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        return Settings()


def save_settings(settings: Settings) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    # Atomic replacement avoids leaving a truncated configuration if Windows
    # shuts down while the file is being written.
    fd, temporary = tempfile.mkstemp(prefix="config-", suffix=".json", dir=CONFIG_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(asdict(settings), handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(temporary, CONFIG_PATH)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


@dataclass(frozen=True)
class Hotkey:
    modifiers: int
    vk: int
    text: str


_KEY_VKS = {
    "backspace": 0x08, "tab": 0x09, "enter": 0x0D, "return": 0x0D,
    "pause": 0x13, "capslock": 0x14, "esc": 0x1B, "escape": 0x1B,
    "space": 0x20, "pageup": 0x21, "pagedown": 0x22, "end": 0x23,
    "home": 0x24, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "printscreen": 0x2C, "insert": 0x2D, "delete": 0x2E,
    "semicolon": 0xBA, "equals": 0xBB, "comma": 0xBC, "minus": 0xBD,
    "period": 0xBE, "slash": 0xBF, "grave": 0xC0,
    "leftbracket": 0xDB, "backslash": 0xDC, "rightbracket": 0xDD,
    "quote": 0xDE,
}
for _index in range(1, 25):
    _KEY_VKS[f"f{_index}"] = 0x6F + _index
for _char in "0123456789abcdefghijklmnopqrstuvwxyz":
    _KEY_VKS[_char] = ord(_char.upper())

_MODIFIER_NAMES = {
    "alt": w.MOD_ALT, "ctrl": w.MOD_CONTROL, "control": w.MOD_CONTROL,
    "shift": w.MOD_SHIFT, "win": w.MOD_WIN, "windows": w.MOD_WIN,
}


def parse_hotkey(text: str) -> Hotkey | None:
    """Parse a human-readable hotkey, returning None for an empty/disabled one.

    Raises ValueError for malformed shortcuts.  At least one non-modifier key
    is required; modifier-only shortcuts are deliberately not supported by
    RegisterHotKey.
    """
    text = (text or "").strip().lower().replace(" ", "")
    if text in {"", "none", "*none*", "disabled", "off"}:
        return None
    parts = [part for part in re.split(r"[+\-]", text) if part]
    if not parts:
        raise ValueError("The shortcut is empty.")
    modifiers = 0
    key_name = ""
    for part in parts:
        if part in _MODIFIER_NAMES and not key_name:
            modifiers |= _MODIFIER_NAMES[part]
        else:
            if key_name:
                raise ValueError("Only one non-modifier key can be used.")
            key_name = part
    if key_name not in _KEY_VKS:
        raise ValueError(f"Unsupported shortcut key: {key_name or '(missing)'}")
    names = []
    if modifiers & w.MOD_CONTROL:
        names.append("ctrl")
    if modifiers & w.MOD_SHIFT:
        names.append("shift")
    if modifiers & w.MOD_ALT:
        names.append("alt")
    if modifiers & w.MOD_WIN:
        names.append("win")
    names.append(key_name)
    return Hotkey(modifiers, _KEY_VKS[key_name], "+".join(names))


def format_hotkey(text: str) -> str:
    try:
        parsed = parse_hotkey(text)
    except ValueError:
        return text
    return parsed.text if parsed else "none"
