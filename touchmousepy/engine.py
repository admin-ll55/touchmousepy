"""Windows input engine.

A dedicated native thread owns all hooks and the message-only window.  Tk never
runs on this thread; communication back to the configurator is event based.

Multi-device capture is deliberately suspended while the configurator is open.
The global panic shortcut remains registered and can always disable all input
capture.
"""
from __future__ import annotations

import ctypes as C
import logging
import os
import threading
import time
from collections.abc import Callable

from .config import Settings, parse_hotkey, save_settings
from .cursors import CursorOverlays
from .devices import DeviceInfo, MouseState, device_label, raw_device_path
from .monitors import (
    Monitor, enumerate_monitors, monitor_at, monitor_for_window,
    ordered_monitors, virtual_screen_to_absolute,
)
from .resources import application_icon
from . import win32 as w
from .win32 import cursor_position

LOG = logging.getLogger(__name__)
HOST_CLASS = "TouchMousePyHiddenHost"
TRAY_CALLBACK = w.WM_APP + 1
MSG_OPEN = w.WM_APP + 2
MSG_SETTINGS = w.WM_APP + 3
MSG_UI_STATE = w.WM_APP + 4
MSG_STOP = w.WM_APP + 5
MSG_TOGGLE = w.WM_APP + 6
WM_HOTKEY = 0x0312
TPM_RETURNCMD = 0x0100
HOTKEY_SWITCH = 1
HOTKEY_TOGGLE = 2
TIMER_TOUCH = 1
TIMER_OVERLAYS = 2
MENU_OPEN = 1001
MENU_TOGGLE = 1002
MENU_QUIT = 1003
MOUSE_BUTTON_MESSAGES = {
    w.WM_LBUTTONDOWN, w.WM_LBUTTONUP, w.WM_RBUTTONDOWN, w.WM_RBUTTONUP,
    w.WM_MBUTTONDOWN, w.WM_MBUTTONUP, w.WM_XBUTTONDOWN, w.WM_XBUTTONUP,
    w.WM_MOUSEWHEEL, w.WM_MOUSEHWHEEL, w.WM_LBUTTONDBLCLK,
}
SKIPPED_WINDOW_CLASSES = {
    "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW",
    "DV2ControlHost", "Windows.UI.Core.CoreWindow", "Xaml_WindowedPopupClass",
    "TouchMousePyCursorOverlay", HOST_CLASS,
}

EventCallback = Callable[[str, object], None]


class InputEngine:
    def __init__(self, settings: Settings, callback: EventCallback) -> None:
        self._settings = settings.copy()
        self._settings_lock = threading.RLock()
        self._callback = callback
        self._thread: threading.Thread | None = None
        self._thread_id = 0
        self._started = threading.Event()
        self._startup_error: BaseException | None = None
        self._stopping = False
        self._hwnd: int | None = None
        self._instance = None
        self._host_wnd_proc = None
        self._mouse_hook_proc = None
        self._keyboard_hook_proc = None
        self._foreground_event_proc = None
        self._window_event_proc = None
        self._mouse_hook = None
        self._keyboard_hook = None
        self._foreground_hook = None
        self._window_hook = None
        self._tray_added = False
        self._tray_icon = None
        self._owns_tray_icon = False
        self._config_open = True
        self._monitors: list[Monitor] = []
        self._confined_monitor_name = ""
        self._last_interaction_monitor = ""
        self._last_mouse_point = cursor_position()
        self._last_mouse_monitor = ""
        self._mouse_focus = 0
        self._foreground_hwnd = 0
        self._touch_active = False
        self._touch_saved_focus = 0
        self._touch_monitor_name = ""
        self._focus_return_pending = False
        self._moved_windows: dict[int, float] = {}
        self._devices: dict[str, DeviceInfo] = {}
        self._devices_lock = threading.RLock()
        self._mouse_states: dict[str, MouseState] = {}
        self._keyboard_focus: dict[str, int] = {}
        self._active_mouse_path = ""
        self._last_keyboard_path = ""
        self._overlays = CursorOverlays()

    # ------------------------------------------------------------------ public
    def start(self, timeout: float = 8.0) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._started.clear()
        self._startup_error = None
        self._stopping = False
        self._thread = threading.Thread(target=self._run, name="TouchMousePy.Win32", daemon=True)
        self._thread.start()
        if not self._started.wait(timeout):
            raise TimeoutError("The Windows input engine did not start in time.")
        if self._startup_error:
            raise RuntimeError(str(self._startup_error)) from self._startup_error

    def stop(self, timeout: float = 5.0) -> None:
        self._stopping = True
        if self._hwnd:
            w.PostMessageW(self._hwnd, w.WM_CLOSE, 0, 0)
        elif self._thread_id:
            w.PostThreadMessageW(self._thread_id, w.WM_QUIT, 0, 0)
        if self._thread and self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout)

    def update_settings(self, settings: Settings) -> None:
        with self._settings_lock:
            self._settings = settings.copy()
        if self._hwnd:
            w.PostMessageW(self._hwnd, MSG_SETTINGS, 0, 0)

    def get_settings(self) -> Settings:
        with self._settings_lock:
            return self._settings.copy()

    def set_config_open(self, is_open: bool) -> None:
        self._config_open = bool(is_open)
        if self._hwnd:
            w.PostMessageW(self._hwnd, MSG_UI_STATE, int(is_open), 0)

    def request_open(self) -> None:
        if self._hwnd:
            w.PostMessageW(self._hwnd, MSG_OPEN, 0, 0)

    def toggle_active(self) -> None:
        if self._hwnd:
            w.PostMessageW(self._hwnd, MSG_TOGGLE, 0, 0)

    def device_snapshot(self) -> list[dict[str, str | int]]:
        with self._devices_lock:
            devices = list(self._devices.values())
        return [
            {"handle": item.handle, "path": item.path, "kind": item.kind, "label": item.label}
            for item in sorted(devices, key=lambda entry: (entry.kind, entry.label, entry.path))
        ]

    # --------------------------------------------------------------- lifecycle
    def _run(self) -> None:
        self._thread_id = w.GetCurrentThreadId()
        try:
            self._initialize()
            self._started.set()
            message = w.MSG()
            while not self._stopping:
                result = w.GetMessageW(C.byref(message), None, 0, 0)
                if result == 0:
                    break
                if result == -1:
                    LOG.error("GetMessageW failed with error %s", C.get_last_error())
                    break
                w.TranslateMessage(C.byref(message))
                w.DispatchMessageW(C.byref(message))
        except BaseException as exc:  # startup and unexpected native failures
            LOG.exception("Input engine stopped unexpectedly")
            self._startup_error = exc
            self._started.set()
            self._emit("error", str(exc))
        finally:
            self._cleanup()
            self._started.set()

    def _initialize(self) -> None:
        self._instance = w.GetModuleHandleW(None)
        self._host_wnd_proc = w.WNDPROC(self._window_proc)
        window_class = w.WNDCLASSW()
        window_class.lpfnWndProc = self._host_wnd_proc
        window_class.hInstance = self._instance
        window_class.hIcon = self._load_icon()
        window_class.lpszClassName = HOST_CLASS
        if not w.RegisterClassW(C.byref(window_class)) and C.get_last_error() != 1410:
            raise OSError(C.get_last_error(), "Could not register the native host window class")
        self._hwnd = w.CreateWindowExW(
            0, HOST_CLASS, "Touch Mouse Py", 0, 0, 0, 0, 0,
            w.HWND_MESSAGE, None, self._instance, None,
        )
        if not self._hwnd:
            raise OSError(C.get_last_error(), "Could not create the native message window")
        self._overlays.initialize(self._instance)
        self._monitors = enumerate_monitors()
        self._confined_monitor_name = self._monitor_name_at(*self._last_mouse_point)
        self._last_mouse_monitor = self._confined_monitor_name
        self._foreground_hwnd = int(w.GetForegroundWindow() or 0)
        self._mouse_focus = self._foreground_hwnd

        self._mouse_hook_proc = w.HOOKPROC(self._mouse_hook_callback)
        self._keyboard_hook_proc = w.HOOKPROC(self._keyboard_hook_callback)
        self._mouse_hook = w.SetWindowsHookExW(w.WH_MOUSE_LL, self._mouse_hook_proc, self._instance, 0)
        self._keyboard_hook = w.SetWindowsHookExW(w.WH_KEYBOARD_LL, self._keyboard_hook_proc, self._instance, 0)
        if not self._mouse_hook or not self._keyboard_hook:
            raise OSError(C.get_last_error(), "Could not install low-level input hooks")

        devices = (w.RAWINPUTDEVICE * 2)(
            w.RAWINPUTDEVICE(0x01, 0x02, w.RIDEV_INPUTSINK | w.RIDEV_DEVNOTIFY, self._hwnd),
            w.RAWINPUTDEVICE(0x01, 0x06, w.RIDEV_INPUTSINK | w.RIDEV_DEVNOTIFY, self._hwnd),
        )
        if not w.RegisterRawInputDevices(devices, len(devices), C.sizeof(w.RAWINPUTDEVICE)):
            raise OSError(C.get_last_error(), "Could not register raw mouse and keyboard input")

        self._foreground_event_proc = w.WINEVENTPROC(self._foreground_callback)
        self._window_event_proc = w.WINEVENTPROC(self._window_event_callback)
        self._foreground_hook = w.SetWinEventHook(
            w.EVENT_SYSTEM_FOREGROUND, w.EVENT_SYSTEM_FOREGROUND, None,
            self._foreground_event_proc, 0, 0, w.WINEVENT_OUTOFCONTEXT,
        )
        self._window_hook = w.SetWinEventHook(
            w.EVENT_OBJECT_CREATE, w.EVENT_OBJECT_SHOW, None,
            self._window_event_proc, 0, 0, w.WINEVENT_OUTOFCONTEXT,
        )
        self._add_tray_icon()
        self._register_hotkeys()
        w.SetTimer(self._hwnd, TIMER_OVERLAYS, 1000, None)
        self._refresh_overlays()
        LOG.info("Windows input engine started")

    def _cleanup(self) -> None:
        for hook in (self._mouse_hook, self._keyboard_hook):
            if hook:
                w.UnhookWindowsHookEx(hook)
        self._mouse_hook = self._keyboard_hook = None
        for hook in (self._foreground_hook, self._window_hook):
            if hook:
                w.UnhookWinEvent(hook)
        self._foreground_hook = self._window_hook = None
        if self._hwnd:
            for hotkey_id in (HOTKEY_SWITCH, HOTKEY_TOGGLE):
                w.UnregisterHotKey(self._hwnd, hotkey_id)
            w.KillTimer(self._hwnd, TIMER_TOUCH)
            w.KillTimer(self._hwnd, TIMER_OVERLAYS)
        self._overlays.close()
        if self._tray_added and self._hwnd:
            data = self._notify_icon_data(0)
            w.Shell_NotifyIconW(w.NIM_DELETE, C.byref(data))
            self._tray_added = False
        if self._hwnd:
            w.DestroyWindow(self._hwnd)
            self._hwnd = None
        if self._owns_tray_icon and self._tray_icon:
            w.DestroyIcon(self._tray_icon)
            self._tray_icon = None
            self._owns_tray_icon = False

    # ------------------------------------------------------------ window proc
    def _window_proc(self, hwnd, message, wparam, lparam):
        try:
            if message == w.WM_INPUT:
                self._handle_raw_input(int(lparam))
                # Foreground Raw Input messages are passed through DefWindowProc
                # so Windows can perform its documented cleanup.
                return w.DefWindowProcW(hwnd, message, wparam, lparam)
            if message == w.WM_INPUT_DEVICE_CHANGE:
                if int(wparam) == w.GIDC_REMOVAL:
                    self._remove_device(int(lparam))
                return 0
            if message == WM_HOTKEY:
                if int(wparam) == HOTKEY_SWITCH:
                    self._switch_monitor()
                elif int(wparam) == HOTKEY_TOGGLE:
                    self._toggle_active_on_thread()
                return 0
            if message == w.WM_TIMER:
                if int(wparam) == TIMER_TOUCH:
                    w.KillTimer(hwnd, TIMER_TOUCH)
                    self._finish_touch()
                elif int(wparam) == TIMER_OVERLAYS:
                    self._monitors = enumerate_monitors()
                    self._refresh_overlays()
                return 0
            if message == TRAY_CALLBACK:
                notification = int(lparam) & 0xFFFF
                if notification in (w.WM_LBUTTONUP, w.WM_LBUTTONDBLCLK):
                    self._emit("open", None)
                elif notification == w.WM_RBUTTONUP:
                    self._show_tray_menu()
                return 0
            if message == MSG_OPEN:
                self._emit("open", None)
                return 0
            if message == MSG_TOGGLE:
                self._toggle_active_on_thread()
                return 0
            if message == MSG_SETTINGS:
                if not self._settings.active or not self._settings.separate_mouse_touch:
                    self._touch_active = False
                    self._focus_return_pending = False
                    self._touch_saved_focus = 0
                self._register_hotkeys()
                self._update_tray_tip()
                self._refresh_overlays()
                return 0
            if message == MSG_UI_STATE:
                self._config_open = bool(wparam)
                if self._config_open:
                    self._touch_active = False
                    self._focus_return_pending = False
                    self._touch_saved_focus = 0
                    self._overlays.update({})
                else:
                    self._last_mouse_point = cursor_position()
                    self._confined_monitor_name = self._monitor_name_at(*self._last_mouse_point)
                return 0
            if message == w.WM_CLOSE:
                w.DestroyWindow(hwnd)
                return 0
            if message == w.WM_DESTROY:
                w.PostQuitMessage(0)
                return 0
        except Exception:
            LOG.exception("Native window message %s failed", message)
        return w.DefWindowProcW(hwnd, message, wparam, lparam)

    # -------------------------------------------------------------- tray icon
    def _load_icon(self):
        if not self._tray_icon:
            icon_path = application_icon()
            if icon_path.is_file():
                self._tray_icon = w.LoadImageW(
                    None, str(icon_path), w.IMAGE_ICON,
                    w.GetSystemMetrics(w.SM_CXSMICON), w.GetSystemMetrics(w.SM_CYSMICON),
                    w.LR_LOADFROMFILE,
                )
                self._owns_tray_icon = bool(self._tray_icon)
            if not self._tray_icon:
                LOG.warning("Custom icon could not be loaded; using the neutral Windows application icon")
                self._tray_icon = w.LoadIconW(None, C.cast(w.IDI_APPLICATION, w.LPCWSTR))
        return self._tray_icon

    def _notify_icon_data(self, flags: int) -> w.NOTIFYICONDATAW:
        data = w.NOTIFYICONDATAW()
        data.cbSize = C.sizeof(data)
        data.hWnd = self._hwnd
        data.uID = 1
        data.uFlags = flags
        data.uCallbackMessage = TRAY_CALLBACK
        data.hIcon = self._load_icon()
        data.szTip = "Touch Mouse Py"
        return data

    def _add_tray_icon(self) -> None:
        data = self._notify_icon_data(w.NIF_MESSAGE | w.NIF_ICON | w.NIF_TIP | w.NIF_SHOWTIP)
        self._tray_added = bool(w.Shell_NotifyIconW(w.NIM_ADD, C.byref(data)))
        if not self._tray_added:
            LOG.warning("The tray icon could not be created (error %s)", C.get_last_error())
        self._update_tray_tip()

    def _update_tray_tip(self) -> None:
        if not self._tray_added:
            return
        data = self._notify_icon_data(w.NIF_TIP | w.NIF_SHOWTIP)
        data.szTip = f"Touch Mouse Py — {'ON' if self._settings.active else 'OFF'}"[:127]
        w.Shell_NotifyIconW(w.NIM_MODIFY, C.byref(data))

    def _show_tray_menu(self) -> None:
        menu = w.CreatePopupMenu()
        if not menu:
            return
        state = "Disable" if self._settings.active else "Enable"
        w.AppendMenuW(menu, w.MF_STRING, MENU_OPEN, "Open configurator")
        w.AppendMenuW(menu, w.MF_STRING, MENU_TOGGLE, state)
        w.AppendMenuW(menu, w.MF_SEPARATOR, 0, None)
        w.AppendMenuW(menu, w.MF_STRING, MENU_QUIT, "Quit")
        x, y = cursor_position()
        w.SetForegroundWindow(self._hwnd)
        command = w.TrackPopupMenu(
            menu, TPM_RETURNCMD | w.TPM_RIGHTBUTTON | w.TPM_BOTTOMALIGN,
            x, y, 0, self._hwnd, None,
        )
        w.DestroyMenu(menu)
        if command == MENU_OPEN:
            self._emit("open", None)
        elif command == MENU_TOGGLE:
            self._toggle_active_on_thread()
        elif command == MENU_QUIT:
            self._emit("quit", None)

    # ---------------------------------------------------------------- settings
    def _register_hotkeys(self) -> None:
        if not self._hwnd:
            return
        for hotkey_id in (HOTKEY_SWITCH, HOTKEY_TOGGLE):
            w.UnregisterHotKey(self._hwnd, hotkey_id)
        for hotkey_id, text, label in (
            (HOTKEY_SWITCH, self._settings.switch_hotkey, "monitor switch"),
            (HOTKEY_TOGGLE, self._settings.toggle_hotkey, "emergency toggle"),
        ):
            try:
                hotkey = parse_hotkey(text)
            except ValueError as exc:
                self._emit("warning", f"Invalid {label} shortcut: {exc}")
                continue
            if hotkey and not w.RegisterHotKey(self._hwnd, hotkey_id, hotkey.modifiers | w.MOD_NOREPEAT, hotkey.vk):
                self._emit("warning", f"Windows could not register the {label} shortcut ({hotkey.text}). It may already be in use.")

    def _toggle_active_on_thread(self) -> None:
        with self._settings_lock:
            self._settings.active = not self._settings.active
            settings = self._settings.copy()
        if not settings.active:
            self._touch_active = False
            self._focus_return_pending = False
            self._overlays.update({})
        try:
            save_settings(settings)
        except OSError as exc:
            self._emit("warning", f"Could not save settings: {exc}")
        self._update_tray_tip()
        self._refresh_overlays()
        self._emit("settings", settings)

    @property
    def _capture_enabled(self) -> bool:
        return self._settings.active and not self._config_open and not self._stopping

    # ------------------------------------------------------------------- hooks
    def _mouse_hook_callback(self, code, message, lparam):
        if code < 0:
            return w.CallNextHookEx(self._mouse_hook, code, message, lparam)
        try:
            data = C.cast(lparam, C.POINTER(w.MSLLHOOKSTRUCT)).contents
            point = (int(data.pt.x), int(data.pt.y))
            touch = w.is_touch_extra_info(data.dwExtraInfo)
            own_injection = (int(data.dwExtraInfo) & 0xFFFFFFFF) == w.INJECTED_SIGNATURE
            if not self._capture_enabled:
                return w.CallNextHookEx(self._mouse_hook, code, message, lparam)
            if touch:
                if self._settings.separate_mouse_touch:
                    self._handle_touch_mouse(int(message), point)
                return w.CallNextHookEx(self._mouse_hook, code, message, lparam)
            if (data.flags & w.LLMHF_INJECTED) or own_injection:
                return w.CallNextHookEx(self._mouse_hook, code, message, lparam)
            if self._settings.multi_mouse:
                # Raw Input re-injects this event at the correct virtual pointer.
                return 1
            if self._touch_active and self._settings.separate_mouse_touch:
                # Raw Input supplies relative physical movement while a touch is down.
                return 1
            self._focus_return_if_needed()
            self._last_mouse_point = point
            self._last_mouse_monitor = self._monitor_name_at(*point)
            if int(message) in MOUSE_BUTTON_MESSAGES:
                self._last_interaction_monitor = self._last_mouse_monitor
            if int(message) == w.WM_MOUSEMOVE and self._settings.confine_mouse:
                monitor = self._current_classic_monitor()
                if monitor and not monitor.contains(*point):
                    confined = monitor.clamp(*point)
                    self._last_mouse_point = confined
                    self._last_mouse_monitor = monitor.name
                    w.SetCursorPos(*confined)
                    return 1
            return w.CallNextHookEx(self._mouse_hook, code, message, lparam)
        except Exception:
            LOG.exception("Mouse hook failure; passing input through")
            return w.CallNextHookEx(self._mouse_hook, code, message, lparam)

    def _keyboard_hook_callback(self, code, message, lparam):
        if code < 0:
            return w.CallNextHookEx(self._keyboard_hook, code, message, lparam)
        try:
            data = C.cast(lparam, C.POINTER(w.KBDLLHOOKSTRUCT)).contents
            own_injection = (int(data.dwExtraInfo) & 0xFFFFFFFF) == w.INJECTED_SIGNATURE
            if not self._capture_enabled or (data.flags & w.LLKHF_INJECTED) or own_injection:
                return w.CallNextHookEx(self._keyboard_hook, code, message, lparam)
            if self._settings.multi_keyboard:
                # Raw Input performs per-device focus routing and re-injection.
                return 1
            self._focus_return_if_needed()
        except Exception:
            LOG.exception("Keyboard hook failure; passing input through")
        return w.CallNextHookEx(self._keyboard_hook, code, message, lparam)

    # --------------------------------------------------------------- raw input
    def _handle_raw_input(self, handle: int) -> None:
        size = w.UINT(0)
        header_size = C.sizeof(w.RAWINPUTHEADER)
        if w.GetRawInputData(handle, w.RIDI_INPUT, None, C.byref(size), header_size) != 0:
            return
        if size.value < header_size or size.value > 1024 * 1024:
            return
        buffer = C.create_string_buffer(size.value)
        result = w.GetRawInputData(handle, w.RIDI_INPUT, buffer, C.byref(size), header_size)
        if result in (0, 0xFFFFFFFF):
            return
        raw = C.cast(buffer, C.POINTER(w.RAWINPUT)).contents
        device_handle = int(raw.header.hDevice or 0)
        if not device_handle:
            return  # SendInput and other device-less synthetic input.
        if raw.header.dwType == w.RIM_TYPEMOUSE:
            mouse = raw.data.mouse
            if int(mouse.ulExtraInformation) & 0xFFFFFFFF == w.INJECTED_SIGNATURE:
                return
            info = self._register_device(device_handle, "mouse")
            self._handle_raw_mouse(info, mouse)
        elif raw.header.dwType == w.RIM_TYPEKEYBOARD:
            keyboard = raw.data.keyboard
            if int(keyboard.ExtraInformation) & 0xFFFFFFFF == w.INJECTED_SIGNATURE:
                return
            info = self._register_device(device_handle, "keyboard")
            self._handle_raw_keyboard(info, keyboard)

    def _register_device(self, handle: int, kind: str) -> DeviceInfo:
        path = raw_device_path(handle)
        with self._devices_lock:
            existing = self._devices.get(path)
            if existing:
                existing.handle = handle
                return existing
            info = DeviceInfo(handle, path, kind, device_label(path, kind))
            self._devices[path] = info
        if kind == "mouse":
            x, y = cursor_position()
            monitor_name = self._settings.mouse_monitors.get(path, self._monitor_name_at(x, y))
            monitor = self._monitor_by_name(monitor_name)
            if monitor_name and monitor and path in self._settings.mouse_monitors:
                x, y = monitor.center
            self._mouse_states[path] = MouseState(handle, path, x, y, monitor_name, self._mouse_focus)
            if not self._active_mouse_path:
                self._active_mouse_path = path
        self._emit("devices", None)
        return info

    def _remove_device(self, handle: int) -> None:
        removed = []
        with self._devices_lock:
            for path, info in list(self._devices.items()):
                if info.handle == handle:
                    removed.append(path)
                    del self._devices[path]
        for path in removed:
            self._mouse_states.pop(path, None)
            self._keyboard_focus.pop(path, None)
        if removed:
            self._emit("devices", None)

    def _handle_raw_mouse(self, info: DeviceInfo, mouse) -> None:
        state = self._mouse_states.get(info.path)
        if not state:
            return
        state.last_active = time.monotonic()
        if not self._capture_enabled:
            return
        if not self._settings.multi_mouse:
            if self._touch_active and self._settings.separate_mouse_touch:
                x, y = self._last_mouse_point
                x += int(mouse.lLastX)
                y += int(mouse.lLastY)
                self._last_mouse_point = (x, y)
                self._last_mouse_monitor = self._monitor_name_at(x, y)
                w.SetCursorPos(x, y)
            return

        previous_path = self._active_mouse_path
        previous = self._mouse_states.get(previous_path)
        self._active_mouse_path = info.path
        old_x, old_y = state.x, state.y
        if int(mouse.usFlags) & w.MOUSE_MOVE_ABSOLUTE:
            vx = w.GetSystemMetrics(w.SM_XVIRTUALSCREEN)
            vy = w.GetSystemMetrics(w.SM_YVIRTUALSCREEN)
            vw = max(1, w.GetSystemMetrics(w.SM_CXVIRTUALSCREEN))
            vh = max(1, w.GetSystemMetrics(w.SM_CYVIRTUALSCREEN))
            state.x = vx + round(int(mouse.lLastX) * vw / 65535)
            state.y = vy + round(int(mouse.lLastY) * vh / 65535)
        else:
            state.x += int(mouse.lLastX)
            state.y += int(mouse.lLastY)

        monitor = monitor_at(state.x, state.y)
        if self._settings.confine_mouse:
            selected = self._monitor_for_mouse(state)
            if selected:
                state.x, state.y = selected.clamp(state.x, state.y)
                state.monitor_name = selected.name
                monitor = selected
        if monitor:
            state.monitor_name = monitor.name
        if previous_path != info.path and self._settings.multi_mouse_return_focus:
            allow = True
            if self._settings.multi_mouse_unless_same_monitor and previous:
                allow = previous.monitor_name != state.monitor_name
            if allow:
                self._set_focus(state.focus_hwnd)
        self._focus_return_if_needed()

        moved = (old_x, old_y) != (state.x, state.y)
        if moved or previous_path != info.path:
            self._send_mouse(state.x, state.y, w.MOUSEEVENTF_MOVE)
        self._last_mouse_point = (state.x, state.y)
        self._last_mouse_monitor = state.monitor_name

        flags = int(mouse.usButtonFlags)
        mapping = (
            (w.RI_MOUSE_LEFT_BUTTON_DOWN, w.MOUSEEVENTF_LEFTDOWN, True),
            (w.RI_MOUSE_LEFT_BUTTON_UP, w.MOUSEEVENTF_LEFTUP, False),
            (w.RI_MOUSE_RIGHT_BUTTON_DOWN, w.MOUSEEVENTF_RIGHTDOWN, True),
            (w.RI_MOUSE_RIGHT_BUTTON_UP, w.MOUSEEVENTF_RIGHTUP, False),
            (w.RI_MOUSE_MIDDLE_BUTTON_DOWN, w.MOUSEEVENTF_MIDDLEDOWN, True),
            (w.RI_MOUSE_MIDDLE_BUTTON_UP, w.MOUSEEVENTF_MIDDLEUP, False),
            (w.RI_MOUSE_BUTTON_4_DOWN, w.MOUSEEVENTF_XDOWN, True),
            (w.RI_MOUSE_BUTTON_4_UP, w.MOUSEEVENTF_XUP, False),
            (w.RI_MOUSE_BUTTON_5_DOWN, w.MOUSEEVENTF_XDOWN, True),
            (w.RI_MOUSE_BUTTON_5_UP, w.MOUSEEVENTF_XUP, False),
        )
        for raw_flag, send_flag, is_down in mapping:
            if flags & raw_flag:
                button_data = 2 if raw_flag in (w.RI_MOUSE_BUTTON_5_DOWN, w.RI_MOUSE_BUTTON_5_UP) else 1
                if raw_flag not in (w.RI_MOUSE_BUTTON_4_DOWN, w.RI_MOUSE_BUTTON_4_UP, w.RI_MOUSE_BUTTON_5_DOWN, w.RI_MOUSE_BUTTON_5_UP):
                    button_data = 0
                self._send_mouse(state.x, state.y, send_flag, button_data)
                if is_down:
                    self._last_interaction_monitor = state.monitor_name
        wheel_data = int(mouse.usButtonData)
        if wheel_data > 32767:
            wheel_data -= 65536
        if flags & w.RI_MOUSE_WHEEL:
            self._send_mouse(state.x, state.y, w.MOUSEEVENTF_WHEEL, wheel_data & 0xFFFFFFFF)
        if flags & w.RI_MOUSE_HWHEEL:
            self._send_mouse(state.x, state.y, w.MOUSEEVENTF_HWHEEL, wheel_data & 0xFFFFFFFF)
        self._refresh_overlays()

    def _send_mouse(self, x: int, y: int, flags: int, data: int = 0) -> None:
        dx, dy = virtual_screen_to_absolute(x, y)
        event = w.INPUT()
        event.type = w.INPUT_MOUSE
        event.data.mi = w.MOUSEINPUT(
            dx, dy, int(data) & 0xFFFFFFFF,
            flags | w.MOUSEEVENTF_MOVE | w.MOUSEEVENTF_ABSOLUTE | w.MOUSEEVENTF_VIRTUALDESK,
            0, w.INJECTED_SIGNATURE,
        )
        # Absolute coordinates are harmless for button/wheel events and ensure
        # that a newly activated mouse clicks at its own saved pointer.
        if w.SendInput(1, C.byref(event), C.sizeof(event)) != 1:
            LOG.warning("SendInput(mouse) failed with error %s", C.get_last_error())

    def _handle_raw_keyboard(self, info: DeviceInfo, keyboard) -> None:
        self._last_keyboard_path = info.path
        if not self._capture_enabled or not self._settings.multi_keyboard:
            return
        vk = int(keyboard.VKey)
        if vk in (0, 255):
            return
        self._focus_return_if_needed()
        target = self._keyboard_target(info.path)
        if target:
            self._set_focus(target)
        else:
            # A window-assigned keyboard starts with the current window and
            # subsequently follows that keyboard's own focus history.
            self._keyboard_focus[info.path] = self._valid_root(w.GetForegroundWindow())
        flags = 0
        if int(keyboard.Flags) & (w.RI_KEY_E0 | w.RI_KEY_E1):
            flags |= w.KEYEVENTF_EXTENDEDKEY
        is_up = bool(int(keyboard.Flags) & w.RI_KEY_BREAK) or int(keyboard.Message) in (w.WM_KEYUP, w.WM_SYSKEYUP)
        if is_up:
            flags |= w.KEYEVENTF_KEYUP
        event = w.INPUT()
        event.type = w.INPUT_KEYBOARD
        event.data.ki = w.KEYBDINPUT(vk, int(keyboard.MakeCode), flags, 0, w.INJECTED_SIGNATURE)
        if w.SendInput(1, C.byref(event), C.sizeof(event)) != 1:
            LOG.warning("SendInput(keyboard) failed with error %s", C.get_last_error())

    def _keyboard_target(self, keyboard_path: str) -> int:
        assignment = self._settings.keyboard_assignments.get(keyboard_path)
        if not assignment:
            if self._settings.multi_mouse:
                return 0  # non-assigned until the user pairs the keyboard
            return self._keyboard_focus.get(keyboard_path, 0)
        mode = assignment.get("mode", "none")
        if mode == "window":
            return self._keyboard_focus.get(keyboard_path, 0)
        if mode == "mouse":
            mouse_path = assignment.get("mouse", "")
            state = self._mouse_states.get(mouse_path)
            return state.focus_hwnd if state else 0
        return 0

    # ------------------------------------------------------------------- touch
    def _handle_touch_mouse(self, message: int, point: tuple[int, int]) -> None:
        if message in (w.WM_LBUTTONDOWN, w.WM_RBUTTONDOWN, w.WM_MBUTTONDOWN):
            if not self._touch_active:
                self._touch_saved_focus = self._valid_root(w.GetForegroundWindow())
                self._touch_monitor_name = self._monitor_name_at(*point)
                self._last_interaction_monitor = self._touch_monitor_name
            self._touch_active = True
            self._focus_return_pending = False
        elif message in (w.WM_LBUTTONUP, w.WM_RBUTTONUP, w.WM_MBUTTONUP) and self._touch_active:
            self._touch_active = False
            if self._hwnd:
                w.SetTimer(self._hwnd, TIMER_TOUCH, 15, None)
            else:
                self._finish_touch()

    def _finish_touch(self) -> None:
        if not self._capture_enabled or not self._settings.separate_mouse_touch:
            return
        if self._settings.multi_mouse and self._active_mouse_path in self._mouse_states:
            state = self._mouse_states[self._active_mouse_path]
            self._last_mouse_point = (state.x, state.y)
        w.SetCursorPos(*self._last_mouse_point)
        if self._settings.instant_focus_after_touch:
            self._restore_touch_focus()
        else:
            self._focus_return_pending = bool(self._touch_saved_focus)

    def _focus_return_if_needed(self) -> None:
        if self._focus_return_pending:
            self._restore_touch_focus()

    def _restore_touch_focus(self) -> None:
        self._focus_return_pending = False
        saved_focus = self._touch_saved_focus
        self._touch_saved_focus = 0
        if not self._settings.return_focus_after_touch or not saved_focus:
            return
        if self._settings.touch_unless_same_monitor:
            mouse_monitor = self._last_mouse_monitor or self._monitor_name_at(*self._last_mouse_point)
            if mouse_monitor and mouse_monitor == self._touch_monitor_name:
                return
        self._set_focus(saved_focus)

    # ----------------------------------------------------------------- monitors
    def _monitor_name_at(self, x: int, y: int) -> str:
        monitor = monitor_at(x, y)
        return monitor.name if monitor else ""

    def _monitor_by_name(self, name: str) -> Monitor | None:
        return next((monitor for monitor in self._monitors if monitor.name == name), None)

    def _current_classic_monitor(self) -> Monitor | None:
        monitor = self._monitor_by_name(self._confined_monitor_name)
        if monitor:
            return monitor
        monitor = monitor_at(*self._last_mouse_point)
        self._confined_monitor_name = monitor.name if monitor else ""
        return monitor

    def _monitor_for_mouse(self, state: MouseState) -> Monitor | None:
        monitor = self._monitor_by_name(state.monitor_name)
        return monitor or monitor_at(state.x, state.y)

    def _switch_monitor(self) -> None:
        if not self._settings.active:
            return
        monitors = ordered_monitors(self._monitors or enumerate_monitors(), self._settings.monitor_order, self._settings.excluded_monitors)
        if len(monitors) < 2:
            return
        if self._settings.multi_mouse and self._capture_enabled and self._active_mouse_path:
            state = self._mouse_states.get(self._active_mouse_path)
            if not state:
                return
            current = self._monitor_for_mouse(state) or monitor_at(state.x, state.y)
            names = [monitor.name for monitor in monitors]
            index = names.index(current.name) + 1 if current and current.name in names else 0
            target = monitors[index % len(monitors)]
            state.x, state.y = target.center
            state.monitor_name = target.name
            self._last_mouse_point = target.center
            self._send_mouse(state.x, state.y, w.MOUSEEVENTF_MOVE)
            self._refresh_overlays()
            return
        current = self._current_classic_monitor()
        names = [monitor.name for monitor in monitors]
        index = names.index(current.name) + 1 if current and current.name in names else 0
        target = monitors[index % len(monitors)]
        self._confined_monitor_name = target.name
        self._last_mouse_monitor = target.name
        self._last_mouse_point = target.center
        w.SetCursorPos(*target.center)

    # --------------------------------------------------------------- focus/UI
    def _foreground_callback(self, _hook, event, hwnd, object_id, _child, _thread, _time):
        if event != w.EVENT_SYSTEM_FOREGROUND or not hwnd or object_id != w.OBJID_WINDOW:
            return
        try:
            root = self._valid_root(hwnd)
            if not root or self._is_own_window(root):
                return
            self._foreground_hwnd = root
            if not self._touch_active:
                self._mouse_focus = root
                if self._active_mouse_path in self._mouse_states:
                    self._mouse_states[self._active_mouse_path].focus_hwnd = root
                if self._last_keyboard_path:
                    self._keyboard_focus[self._last_keyboard_path] = root
        except Exception:
            LOG.exception("Foreground window tracking failed")

    def _window_event_callback(self, _hook, event, hwnd, object_id, _child, _thread, _time):
        if event != w.EVENT_OBJECT_SHOW or not hwnd or object_id != w.OBJID_WINDOW:
            return
        try:
            if not self._capture_enabled or not self._settings.move_windows_to_interaction:
                return
            if not self._last_interaction_monitor or not self._eligible_window(hwnd):
                return
            now = time.monotonic()
            if now - self._moved_windows.get(int(hwnd), 0) < 0.75:
                return
            target = self._monitor_by_name(self._last_interaction_monitor) or monitor_at(*self._last_mouse_point)
            current = monitor_for_window(hwnd)
            if not target or not current or target.name == current.name:
                return
            self._move_window_to_monitor(int(hwnd), target)
            self._moved_windows[int(hwnd)] = now
            if len(self._moved_windows) > 200:
                cutoff = now - 30
                self._moved_windows = {key: value for key, value in self._moved_windows.items() if value > cutoff}
        except Exception:
            LOG.exception("Could not move window %s to the active monitor", hwnd)

    def _eligible_window(self, hwnd: int) -> bool:
        root = self._valid_root(hwnd)
        if not root or root != int(hwnd) or self._is_own_window(root):
            return False
        if not w.IsWindowVisible(root) or w.window_class(root) in SKIPPED_WINDOW_CLASSES:
            return False
        if w.GetWindowLongW(root, w.GWL_EXSTYLE) & w.WS_EX_TOOLWINDOW:
            return False
        return bool(w.window_text(root))

    def _move_window_to_monitor(self, hwnd: int, target: Monitor) -> None:
        if w.IsZoomed(hwnd) or w.IsIconic(hwnd):
            placement = w.WINDOWPLACEMENT()
            placement.length = C.sizeof(placement)
            if not w.GetWindowPlacement(hwnd, C.byref(placement)):
                return
            normal = placement.rcNormalPosition
            center_x = (normal.left + normal.right) // 2
            center_y = (normal.top + normal.bottom) // 2
            target_x, target_y = target.center
            dx, dy = target_x - center_x, target_y - center_y
            normal.left += dx
            normal.right += dx
            normal.top += dy
            normal.bottom += dy
            w.SetWindowPlacement(hwnd, C.byref(placement))
            return
        rect = w.RECT()
        if not w.GetWindowRect(hwnd, C.byref(rect)):
            return
        width = max(320, rect.right - rect.left)
        height = max(160, rect.bottom - rect.top)
        left, top, right, bottom = target.work
        width = min(width, right - left)
        height = min(height, bottom - top)
        x = left + max(0, (right - left - width) // 2)
        y = top + max(0, (bottom - top - height) // 2)
        w.SetWindowPos(hwnd, None, x, y, width, height, w.SWP_NOZORDER | w.SWP_NOACTIVATE | w.SWP_FRAMECHANGED)

    def _valid_root(self, hwnd) -> int:
        value = int(hwnd or 0)
        if not value or not w.IsWindow(value):
            return 0
        root = int(w.GetAncestor(value, w.GA_ROOT) or value)
        return root if w.IsWindow(root) else 0

    def _is_own_window(self, hwnd: int) -> bool:
        process = w.DWORD()
        w.GetWindowThreadProcessId(hwnd, C.byref(process))
        return process.value == os.getpid()

    def _set_focus(self, hwnd: int) -> None:
        root = self._valid_root(hwnd)
        if not root or self._is_own_window(root) or root == int(w.GetForegroundWindow() or 0):
            return
        if w.IsIconic(root):
            w.ShowWindow(root, w.SW_RESTORE)
        if not w.SetForegroundWindow(root):
            LOG.debug("SetForegroundWindow(%s) was declined by Windows", root)

    # ---------------------------------------------------------------- overlays
    def _refresh_overlays(self) -> None:
        if not self._capture_enabled or not self._settings.multi_mouse:
            self._overlays.update({})
            return
        now = time.monotonic()
        cursors: dict[str, tuple[int, int, bool]] = {}
        for path, state in self._mouse_states.items():
            if path == self._active_mouse_path:
                visible = False  # the native Windows pointer represents this mouse
            else:
                visible = not self._settings.hide_inactive_pointers or now - state.last_active < 300
            cursors[path] = (state.x, state.y, visible)
        self._overlays.update(cursors)

    # ------------------------------------------------------------------ events
    def _emit(self, event: str, payload: object) -> None:
        try:
            self._callback(event, payload)
        except Exception:
            LOG.exception("Application event callback failed")
