"""Raw-input device identity and per-device state."""
from __future__ import annotations

import ctypes as C
import time
from dataclasses import dataclass, field

from . import win32 as w


@dataclass
class DeviceInfo:
    handle: int
    path: str
    kind: str  # mouse | keyboard
    label: str


@dataclass
class MouseState:
    handle: int
    path: str
    x: int
    y: int
    monitor_name: str = ""
    focus_hwnd: int = 0
    last_active: float = field(default_factory=time.monotonic)


def raw_device_path(handle: int) -> str:
    if not handle:
        return ""
    size = w.UINT(0)
    w.GetRawInputDeviceInfoW(handle, w.RIDI_DEVICENAME, None, C.byref(size))
    if not size.value:
        return f"device-{int(handle):X}"
    buffer = C.create_unicode_buffer(size.value + 1)
    result = w.GetRawInputDeviceInfoW(handle, w.RIDI_DEVICENAME, buffer, C.byref(size))
    if result in (0, 0xFFFFFFFF):
        return f"device-{int(handle):X}"
    return buffer.value


def device_label(path: str, kind: str) -> str:
    """Produce a useful, stable label without requiring SetupAPI dependencies."""
    if not path:
        return f"Unknown {kind}"
    normalized = path.replace("#", "\\")
    pieces = [piece for piece in normalized.split("\\") if piece]
    vid_pid = next((piece for piece in pieces if piece.upper().startswith("VID_")), "")
    instance = pieces[-1] if pieces else path
    if vid_pid:
        return f"{kind.title()} · {vid_pid} · {instance[-12:]}"
    return f"{kind.title()} · {instance[-24:]}"
