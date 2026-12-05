"""Click-through topmost cursors used for inactive mice in multi-mouse mode."""
from __future__ import annotations

import ctypes as C
import logging

from . import win32 as w

LOG = logging.getLogger(__name__)
CURSOR_CLASS = "TouchMousePyCursorOverlay"


class CursorOverlays:
    def __init__(self) -> None:
        self._windows: dict[str, int] = {}
        self._instance = None
        self._wnd_proc = None

    def initialize(self, instance) -> None:
        self._instance = instance
        self._wnd_proc = w.WNDPROC(self._window_proc)
        window_class = w.WNDCLASSW()
        window_class.lpfnWndProc = self._wnd_proc
        window_class.hInstance = instance
        window_class.hbrBackground = w.CreateSolidBrush(w.COLORREF_TRANSPARENT)
        window_class.lpszClassName = CURSOR_CLASS
        if not w.RegisterClassW(C.byref(window_class)):
            error = C.get_last_error()
            if error != 1410:  # class already exists
                raise ctypes_error("RegisterClassW(cursor overlay)", error)

    def update(self, cursors: dict[str, tuple[int, int, bool]]) -> None:
        wanted = set(cursors)
        for path in list(self._windows):
            if path not in wanted:
                w.DestroyWindow(self._windows.pop(path))
        for path, (x, y, visible) in cursors.items():
            hwnd = self._windows.get(path)
            if not hwnd:
                hwnd = w.CreateWindowExW(
                    w.WS_EX_TOPMOST | w.WS_EX_LAYERED | w.WS_EX_TRANSPARENT | w.WS_EX_NOACTIVATE | w.WS_EX_TOOLWINDOW,
                    CURSOR_CLASS, "Mouse pointer", w.WS_POPUP,
                    int(x), int(y), 26, 32, None, None, self._instance, None,
                )
                if not hwnd:
                    LOG.warning("Could not create pointer overlay (error %s)", C.get_last_error())
                    continue
                w.SetLayeredWindowAttributes(hwnd, w.COLORREF_TRANSPARENT, 0, w.LWA_COLORKEY)
                self._windows[path] = hwnd
            w.SetWindowPos(hwnd, w.HWND_TOPMOST, int(x), int(y), 26, 32, w.SWP_NOACTIVATE)
            w.ShowWindow(hwnd, w.SW_SHOWNOACTIVATE if visible else w.SW_HIDE)

    def close(self) -> None:
        for hwnd in list(self._windows.values()):
            w.DestroyWindow(hwnd)
        self._windows.clear()

    def _window_proc(self, hwnd, message, wparam, lparam):
        if message == w.WM_PAINT:
            paint = w.PAINTSTRUCT()
            hdc = w.BeginPaint(hwnd, C.byref(paint))
            background = w.CreateSolidBrush(w.COLORREF_TRANSPARENT)
            w.FillRect(hdc, C.byref(paint.rcPaint), background)
            w.DeleteObject(background)
            points = (w.POINT * 8)(
                w.POINT(4, 2), w.POINT(4, 23), w.POINT(9, 18), w.POINT(13, 28),
                w.POINT(17, 26), w.POINT(13, 16), w.POINT(20, 16), w.POINT(4, 2),
            )
            brush = w.CreateSolidBrush(0x00FFFFFF)
            pen = w.CreatePen(w.PS_SOLID, 2, 0x00000000)
            old_brush = w.SelectObject(hdc, brush)
            old_pen = w.SelectObject(hdc, pen)
            w.Polygon(hdc, points, len(points))
            w.SelectObject(hdc, old_brush)
            w.SelectObject(hdc, old_pen)
            w.DeleteObject(brush)
            w.DeleteObject(pen)
            w.EndPaint(hwnd, C.byref(paint))
            return 0
        if message == w.WM_DESTROY:
            return 0
        return w.DefWindowProcW(hwnd, message, wparam, lparam)


def ctypes_error(action: str, error: int) -> OSError:
    return OSError(error, f"{action} failed with Windows error {error}")
