"""Monitor enumeration and geometry helpers."""
from __future__ import annotations

import ctypes as C
from dataclasses import dataclass
from functools import cmp_to_key

from . import win32 as w


@dataclass(frozen=True)
class Monitor:
    handle: int
    name: str
    rect: tuple[int, int, int, int]
    work: tuple[int, int, int, int]
    primary: bool = False

    def contains(self, x: int, y: int) -> bool:
        left, top, right, bottom = self.rect
        return left <= x < right and top <= y < bottom

    def clamp(self, x: int, y: int) -> tuple[int, int]:
        left, top, right, bottom = self.rect
        return min(max(x, left), max(left, right - 1)), min(max(y, top), max(top, bottom - 1))

    @property
    def center(self) -> tuple[int, int]:
        left, top, right, bottom = self.work
        return (left + right) // 2, (top + bottom) // 2

    @property
    def label(self) -> str:
        left, top, right, bottom = self.rect
        primary = " · Primary" if self.primary else ""
        return f"{self.name} · {right-left}×{bottom-top} at ({left}, {top}){primary}"


def monitor_from_handle(handle: int) -> Monitor | None:
    info = w.MONITORINFOEXW()
    info.cbSize = C.sizeof(info)
    if not handle or not w.GetMonitorInfoW(handle, C.byref(info)):
        return None
    return Monitor(
        int(handle), info.szDevice, w.rect_tuple(info.rcMonitor),
        w.rect_tuple(info.rcWork), bool(info.dwFlags & w.MONITORINFOF_PRIMARY),
    )


def enumerate_monitors() -> list[Monitor]:
    result: list[Monitor] = []

    @w.MONITORENUMPROC
    def callback(handle, _hdc, _rect, _data):
        monitor = monitor_from_handle(int(handle) if handle else 0)
        if monitor:
            result.append(monitor)
        return True

    w.EnumDisplayMonitors(None, None, callback, 0)
    return result


def monitor_at(x: int, y: int) -> Monitor | None:
    handle = w.MonitorFromPoint(w.POINT(int(x), int(y)), w.MONITOR_DEFAULTTONEAREST)
    return monitor_from_handle(int(handle) if handle else 0)


def monitor_for_window(hwnd: int) -> Monitor | None:
    handle = w.MonitorFromWindow(hwnd, w.MONITOR_DEFAULTTONEAREST)
    return monitor_from_handle(int(handle) if handle else 0)


def _position_key(monitor: Monitor):
    return monitor.rect[0], monitor.rect[1]


def ordered_monitors(monitors: list[Monitor], order: list[str], excluded: list[str]) -> list[Monitor]:
    """Apply saved monitor order while keeping newly connected displays usable."""
    ranks = {name: index for index, name in enumerate(order)}
    known = [m for m in monitors if m.name in ranks and m.name not in excluded]
    new = [m for m in monitors if m.name not in ranks and m.name not in excluded]
    known.sort(key=lambda monitor: ranks[monitor.name])
    new.sort(key=_position_key)
    return known + new


def virtual_screen_to_absolute(x: int, y: int) -> tuple[int, int]:
    """Convert virtual-screen pixels to SendInput's normalized coordinates."""
    vx = w.GetSystemMetrics(w.SM_XVIRTUALSCREEN)
    vy = w.GetSystemMetrics(w.SM_YVIRTUALSCREEN)
    vw = max(1, w.GetSystemMetrics(w.SM_CXVIRTUALSCREEN))
    vh = max(1, w.GetSystemMetrics(w.SM_CYVIRTUALSCREEN))
    dx = round((x - vx) * 65535 / max(1, vw - 1))
    dy = round((y - vy) * 65535 / max(1, vh - 1))
    return dx, dy
