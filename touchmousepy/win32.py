"""Small, typed ctypes binding for the Win32 APIs used by Touch Mouse Py.

The project intentionally uses the standard library only.  Keeping the Windows
Declarations in one module also makes the input engine considerably easier to
read and test.
"""
from __future__ import annotations

import ctypes as C
from ctypes import wintypes as W

user32 = C.WinDLL("user32", use_last_error=True)
kernel32 = C.WinDLL("kernel32", use_last_error=True)
shell32 = C.WinDLL("shell32", use_last_error=True)
gdi32 = C.WinDLL("gdi32", use_last_error=True)

LRESULT = C.c_ssize_t
LONG_PTR = C.c_ssize_t
ULONG_PTR = C.c_size_t
DWORD_PTR = C.c_size_t
UINT_PTR = C.c_size_t
HHOOK = W.HANDLE
HMONITOR = W.HANDLE
HWINEVENTHOOK = W.HANDLE
HICON = W.HANDLE
HBRUSH = W.HANDLE
HGDIOBJ = W.HANDLE
HPEN = W.HANDLE
RECT = W.RECT
LPCWSTR = W.LPCWSTR
DWORD = W.DWORD
UINT = W.UINT
BOOL = W.BOOL
HWND = W.HWND
HANDLE = W.HANDLE
LONG = W.LONG
LPRECT = C.POINTER(W.RECT)

# Window / hook messages
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_PAINT = 0x000F
WM_QUIT = 0x0012
WM_COMMAND = 0x0111
WM_TIMER = 0x0113
WM_INPUT = 0x00FF
WM_INPUT_DEVICE_CHANGE = 0x00FE
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
WM_MBUTTONDOWN = 0x0207
WM_MBUTTONUP = 0x0208
WM_MOUSEWHEEL = 0x020A
WM_XBUTTONDOWN = 0x020B
WM_XBUTTONUP = 0x020C
WM_MOUSEHWHEEL = 0x020E
WM_LBUTTONDBLCLK = 0x0203
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
WM_USER = 0x0400
WM_APP = 0x8000

WH_MOUSE_LL = 14
WH_KEYBOARD_LL = 13
LLMHF_INJECTED = 0x00000001
LLMHF_LOWER_IL_INJECTED = 0x00000002
LLKHF_INJECTED = 0x00000010
LLKHF_UP = 0x00000080
LLKHF_EXTENDED = 0x00000001

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_XDOWN = 0x0080
MOUSEEVENTF_XUP = 0x0100
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000
MOUSEEVENTF_FROMTOUCH = 0xFF515780
MOUSEEVENTF_MASK = 0xFFFFFF00
INJECTED_SIGNATURE = 0x00544D54  # "TMT" in the low bytes.

RI_MOUSE_LEFT_BUTTON_DOWN = 0x0001
RI_MOUSE_LEFT_BUTTON_UP = 0x0002
RI_MOUSE_RIGHT_BUTTON_DOWN = 0x0004
RI_MOUSE_RIGHT_BUTTON_UP = 0x0008
RI_MOUSE_MIDDLE_BUTTON_DOWN = 0x0010
RI_MOUSE_MIDDLE_BUTTON_UP = 0x0020
RI_MOUSE_BUTTON_4_DOWN = 0x0040
RI_MOUSE_BUTTON_4_UP = 0x0080
RI_MOUSE_BUTTON_5_DOWN = 0x0100
RI_MOUSE_BUTTON_5_UP = 0x0200
RI_MOUSE_WHEEL = 0x0400
RI_MOUSE_HWHEEL = 0x0800
MOUSE_MOVE_RELATIVE = 0x0000
MOUSE_MOVE_ABSOLUTE = 0x0001
MOUSE_VIRTUAL_DESKTOP = 0x0002

RIM_TYPEMOUSE = 0
RIM_TYPEKEYBOARD = 1
RIM_TYPEHID = 2
RIDI_INPUT = 0x10000003
RIDI_DEVICENAME = 0x20000007
RIDEV_INPUTSINK = 0x00000100
RIDEV_DEVNOTIFY = 0x00002000
GIDC_ARRIVAL = 1
GIDC_REMOVAL = 2
RI_KEY_MAKE = 0
RI_KEY_BREAK = 1
RI_KEY_E0 = 2
RI_KEY_E1 = 4

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002

# Hotkeys
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

# Monitor / window constants
MONITOR_DEFAULTTONEAREST = 2
MONITORINFOF_PRIMARY = 1
EVENT_SYSTEM_FOREGROUND = 0x0003
EVENT_OBJECT_CREATE = 0x8000
EVENT_OBJECT_SHOW = 0x8002
OBJID_WINDOW = 0
CHILDID_SELF = 0
WINEVENT_OUTOFCONTEXT = 0x0000
GA_ROOT = 2
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOPMOST = 0x00000008
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000
SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
SW_RESTORE = 9
SW_SHOWMAXIMIZED = 3
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
HWND_TOPMOST = C.c_void_p(-1).value
HWND_MESSAGE = C.c_void_p(-3).value
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

# Tray
NIM_ADD = 0
NIM_MODIFY = 1
NIM_DELETE = 2
NIF_MESSAGE = 0x0001
NIF_ICON = 0x0002
NIF_TIP = 0x0004
NIF_SHOWTIP = 0x0080
IMAGE_ICON = 1
IDI_APPLICATION = 32512
IDI_HAND = 32513
LR_LOADFROMFILE = 0x00000010
SM_CXSMICON = 49
SM_CYSMICON = 50
MF_STRING = 0
MF_SEPARATOR = 0x0800
TPM_RIGHTBUTTON = 0x0002
TPM_BOTTOMALIGN = 0x0020
TPM_LEFTALIGN = 0x0000

# GDI
WHITE_BRUSH = 0
BLACK_BRUSH = 4
NULL_BRUSH = 5
PS_SOLID = 0
LWA_COLORKEY = 0x00000001
COLORREF_TRANSPARENT = 0x00FF00FF

# Misc
ERROR_ALREADY_EXISTS = 183
DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = C.c_void_p(-4).value


class POINT(C.Structure):
    _fields_ = [("x", W.LONG), ("y", W.LONG)]


class MSG(C.Structure):
    _fields_ = [
        ("hwnd", W.HWND), ("message", W.UINT),
        ("wParam", W.WPARAM), ("lParam", W.LPARAM),
        ("time", W.DWORD), ("pt", POINT), ("lPrivate", W.DWORD),
    ]


WNDPROC = C.WINFUNCTYPE(LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
HOOKPROC = C.WINFUNCTYPE(LRESULT, C.c_int, W.WPARAM, W.LPARAM)
WINEVENTPROC = C.WINFUNCTYPE(
    None, HWINEVENTHOOK, W.DWORD, W.HWND, W.LONG, W.LONG, W.DWORD, W.DWORD
)
MONITORENUMPROC = C.WINFUNCTYPE(W.BOOL, HMONITOR, W.HDC, LPRECT, W.LPARAM)


class WNDCLASSW(C.Structure):
    _fields_ = [
        ("style", W.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", C.c_int),
        ("cbWndExtra", C.c_int), ("hInstance", W.HINSTANCE), ("hIcon", HICON),
        ("hCursor", W.HANDLE), ("hbrBackground", HBRUSH), ("lpszMenuName", W.LPCWSTR),
        ("lpszClassName", W.LPCWSTR),
    ]


class MSLLHOOKSTRUCT(C.Structure):
    _fields_ = [
        ("pt", POINT), ("mouseData", W.DWORD), ("flags", W.DWORD),
        ("time", W.DWORD), ("dwExtraInfo", ULONG_PTR),
    ]


class KBDLLHOOKSTRUCT(C.Structure):
    _fields_ = [
        ("vkCode", W.DWORD), ("scanCode", W.DWORD), ("flags", W.DWORD),
        ("time", W.DWORD), ("dwExtraInfo", ULONG_PTR),
    ]


class MONITORINFOEXW(C.Structure):
    _fields_ = [
        ("cbSize", W.DWORD), ("rcMonitor", W.RECT), ("rcWork", W.RECT),
        ("dwFlags", W.DWORD), ("szDevice", W.WCHAR * 32),
    ]


class RAWINPUTDEVICE(C.Structure):
    _fields_ = [
        ("usUsagePage", W.USHORT), ("usUsage", W.USHORT),
        ("dwFlags", W.DWORD), ("hwndTarget", W.HWND),
    ]


class RAWINPUTHEADER(C.Structure):
    _fields_ = [
        ("dwType", W.DWORD), ("dwSize", W.DWORD),
        ("hDevice", W.HANDLE), ("wParam", W.WPARAM),
    ]


class _RAWMOUSE_BUTTONS(C.Structure):
    _fields_ = [("usButtonFlags", W.USHORT), ("usButtonData", W.USHORT)]


class _RAWMOUSE_UNION(C.Union):
    _fields_ = [("ulButtons", W.ULONG), ("buttons", _RAWMOUSE_BUTTONS)]


class RAWMOUSE(C.Structure):
    _anonymous_ = ("u",)
    _fields_ = [
        ("usFlags", W.USHORT), ("u", _RAWMOUSE_UNION),
        ("ulRawButtons", W.ULONG), ("lLastX", W.LONG),
        ("lLastY", W.LONG), ("ulExtraInformation", W.ULONG),
    ]


class RAWKEYBOARD(C.Structure):
    _fields_ = [
        ("MakeCode", W.USHORT), ("Flags", W.USHORT), ("Reserved", W.USHORT),
        ("VKey", W.USHORT), ("Message", W.UINT), ("ExtraInformation", W.ULONG),
    ]


class RAWHID(C.Structure):
    _fields_ = [("dwSizeHid", W.DWORD), ("dwCount", W.DWORD), ("bRawData", W.BYTE * 1)]


class RAWINPUTDATA(C.Union):
    _fields_ = [("mouse", RAWMOUSE), ("keyboard", RAWKEYBOARD), ("hid", RAWHID)]


class RAWINPUT(C.Structure):
    _fields_ = [("header", RAWINPUTHEADER), ("data", RAWINPUTDATA)]


class MOUSEINPUT(C.Structure):
    _fields_ = [
        ("dx", W.LONG), ("dy", W.LONG), ("mouseData", W.DWORD),
        ("dwFlags", W.DWORD), ("time", W.DWORD), ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(C.Structure):
    _fields_ = [
        ("wVk", W.WORD), ("wScan", W.WORD), ("dwFlags", W.DWORD),
        ("time", W.DWORD), ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(C.Structure):
    _fields_ = [("uMsg", W.DWORD), ("wParamL", W.WORD), ("wParamH", W.WORD)]


class INPUTDATA(C.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(C.Structure):
    _fields_ = [("type", W.DWORD), ("data", INPUTDATA)]


class GUID(C.Structure):
    _fields_ = [
        ("Data1", W.DWORD), ("Data2", W.WORD), ("Data3", W.WORD),
        ("Data4", W.BYTE * 8),
    ]


class NOTIFYICONDATAW(C.Structure):
    _fields_ = [
        ("cbSize", W.DWORD), ("hWnd", W.HWND), ("uID", W.UINT),
        ("uFlags", W.UINT), ("uCallbackMessage", W.UINT), ("hIcon", HICON),
        ("szTip", W.WCHAR * 128), ("dwState", W.DWORD), ("dwStateMask", W.DWORD),
        ("szInfo", W.WCHAR * 256), ("uTimeoutOrVersion", W.UINT),
        ("szInfoTitle", W.WCHAR * 64), ("dwInfoFlags", W.DWORD),
        ("guidItem", GUID), ("hBalloonIcon", HICON),
    ]


class WINDOWPLACEMENT(C.Structure):
    _fields_ = [
        ("length", W.UINT), ("flags", W.UINT), ("showCmd", W.UINT),
        ("ptMinPosition", POINT), ("ptMaxPosition", POINT),
        ("rcNormalPosition", W.RECT),
    ]


class PAINTSTRUCT(C.Structure):
    _fields_ = [
        ("hdc", W.HDC), ("fErase", W.BOOL), ("rcPaint", W.RECT),
        ("fRestore", W.BOOL), ("fIncUpdate", W.BOOL), ("rgbReserved", W.BYTE * 32),
    ]


# Function signatures.  Explicit restypes are important on 64-bit Windows.
def _sig(dll, name, restype, *argtypes):
    fn = getattr(dll, name)
    fn.restype = restype
    fn.argtypes = list(argtypes)
    return fn


RegisterClassW = _sig(user32, "RegisterClassW", W.ATOM, C.POINTER(WNDCLASSW))
CreateWindowExW = _sig(
    user32, "CreateWindowExW", W.HWND, W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD,
    C.c_int, C.c_int, C.c_int, C.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID,
)
DefWindowProcW = _sig(user32, "DefWindowProcW", LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
DestroyWindow = _sig(user32, "DestroyWindow", W.BOOL, W.HWND)
ShowWindow = _sig(user32, "ShowWindow", W.BOOL, W.HWND, C.c_int)
UpdateWindow = _sig(user32, "UpdateWindow", W.BOOL, W.HWND)
InvalidateRect = _sig(user32, "InvalidateRect", W.BOOL, W.HWND, LPRECT, W.BOOL)
GetMessageW = _sig(user32, "GetMessageW", W.BOOL, C.POINTER(MSG), W.HWND, W.UINT, W.UINT)
TranslateMessage = _sig(user32, "TranslateMessage", W.BOOL, C.POINTER(MSG))
DispatchMessageW = _sig(user32, "DispatchMessageW", LRESULT, C.POINTER(MSG))
PostQuitMessage = _sig(user32, "PostQuitMessage", None, C.c_int)
PostMessageW = _sig(user32, "PostMessageW", W.BOOL, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
PostThreadMessageW = _sig(user32, "PostThreadMessageW", W.BOOL, W.DWORD, W.UINT, W.WPARAM, W.LPARAM)
GetCurrentThreadId = _sig(kernel32, "GetCurrentThreadId", W.DWORD)
GetCurrentProcessId = _sig(kernel32, "GetCurrentProcessId", W.DWORD)
GetModuleHandleW = _sig(kernel32, "GetModuleHandleW", W.HMODULE, W.LPCWSTR)
SetWindowsHookExW = _sig(user32, "SetWindowsHookExW", HHOOK, C.c_int, HOOKPROC, W.HINSTANCE, W.DWORD)
UnhookWindowsHookEx = _sig(user32, "UnhookWindowsHookEx", W.BOOL, HHOOK)
CallNextHookEx = _sig(user32, "CallNextHookEx", LRESULT, HHOOK, C.c_int, W.WPARAM, W.LPARAM)
SetWinEventHook = _sig(
    user32, "SetWinEventHook", HWINEVENTHOOK, W.DWORD, W.DWORD, W.HMODULE,
    WINEVENTPROC, W.DWORD, W.DWORD, W.DWORD,
)
UnhookWinEvent = _sig(user32, "UnhookWinEvent", W.BOOL, HWINEVENTHOOK)
SetTimer = _sig(user32, "SetTimer", UINT_PTR, W.HWND, UINT_PTR, W.UINT, W.LPVOID)
KillTimer = _sig(user32, "KillTimer", W.BOOL, W.HWND, UINT_PTR)

GetCursorPos = _sig(user32, "GetCursorPos", W.BOOL, C.POINTER(POINT))
SetCursorPos = _sig(user32, "SetCursorPos", W.BOOL, C.c_int, C.c_int)
GetSystemMetrics = _sig(user32, "GetSystemMetrics", C.c_int, C.c_int)
MonitorFromPoint = _sig(user32, "MonitorFromPoint", HMONITOR, POINT, W.DWORD)
MonitorFromWindow = _sig(user32, "MonitorFromWindow", HMONITOR, W.HWND, W.DWORD)
GetMonitorInfoW = _sig(user32, "GetMonitorInfoW", W.BOOL, HMONITOR, C.POINTER(MONITORINFOEXW))
EnumDisplayMonitors = _sig(user32, "EnumDisplayMonitors", W.BOOL, W.HDC, LPRECT, MONITORENUMPROC, W.LPARAM)

RegisterHotKey = _sig(user32, "RegisterHotKey", W.BOOL, W.HWND, C.c_int, W.UINT, W.UINT)
UnregisterHotKey = _sig(user32, "UnregisterHotKey", W.BOOL, W.HWND, C.c_int)
RegisterRawInputDevices = _sig(user32, "RegisterRawInputDevices", W.BOOL, C.POINTER(RAWINPUTDEVICE), W.UINT, W.UINT)
GetRawInputData = _sig(user32, "GetRawInputData", W.UINT, W.HANDLE, W.UINT, W.LPVOID, C.POINTER(W.UINT), W.UINT)
GetRawInputDeviceInfoW = _sig(user32, "GetRawInputDeviceInfoW", W.UINT, W.HANDLE, W.UINT, W.LPVOID, C.POINTER(W.UINT))
SendInput = _sig(user32, "SendInput", W.UINT, W.UINT, C.POINTER(INPUT), C.c_int)

GetForegroundWindow = _sig(user32, "GetForegroundWindow", W.HWND)
SetForegroundWindow = _sig(user32, "SetForegroundWindow", W.BOOL, W.HWND)
GetAncestor = _sig(user32, "GetAncestor", W.HWND, W.HWND, W.UINT)
IsWindow = _sig(user32, "IsWindow", W.BOOL, W.HWND)
IsWindowVisible = _sig(user32, "IsWindowVisible", W.BOOL, W.HWND)
IsIconic = _sig(user32, "IsIconic", W.BOOL, W.HWND)
IsZoomed = _sig(user32, "IsZoomed", W.BOOL, W.HWND)
GetWindowRect = _sig(user32, "GetWindowRect", W.BOOL, W.HWND, LPRECT)
SetWindowPos = _sig(user32, "SetWindowPos", W.BOOL, W.HWND, W.HWND, C.c_int, C.c_int, C.c_int, C.c_int, W.UINT)
GetWindowPlacement = _sig(user32, "GetWindowPlacement", W.BOOL, W.HWND, C.POINTER(WINDOWPLACEMENT))
SetWindowPlacement = _sig(user32, "SetWindowPlacement", W.BOOL, W.HWND, C.POINTER(WINDOWPLACEMENT))
GetWindowLongW = _sig(user32, "GetWindowLongW", W.LONG, W.HWND, C.c_int)
GetWindowThreadProcessId = _sig(user32, "GetWindowThreadProcessId", W.DWORD, W.HWND, C.POINTER(W.DWORD))
GetWindowTextW = _sig(user32, "GetWindowTextW", C.c_int, W.HWND, W.LPWSTR, C.c_int)
GetClassNameW = _sig(user32, "GetClassNameW", C.c_int, W.HWND, W.LPWSTR, C.c_int)

Shell_NotifyIconW = _sig(shell32, "Shell_NotifyIconW", W.BOOL, W.DWORD, C.POINTER(NOTIFYICONDATAW))
LoadIconW = _sig(user32, "LoadIconW", HICON, W.HINSTANCE, W.LPCWSTR)
LoadImageW = _sig(user32, "LoadImageW", HICON, W.HINSTANCE, W.LPCWSTR, W.UINT, C.c_int, C.c_int, W.UINT)
DestroyIcon = _sig(user32, "DestroyIcon", W.BOOL, HICON)
CreatePopupMenu = _sig(user32, "CreatePopupMenu", W.HMENU)
AppendMenuW = _sig(user32, "AppendMenuW", W.BOOL, W.HMENU, W.UINT, UINT_PTR, W.LPCWSTR)
TrackPopupMenu = _sig(user32, "TrackPopupMenu", W.BOOL, W.HMENU, W.UINT, C.c_int, C.c_int, C.c_int, W.HWND, LPRECT)
DestroyMenu = _sig(user32, "DestroyMenu", W.BOOL, W.HMENU)

BeginPaint = _sig(user32, "BeginPaint", W.HDC, W.HWND, C.POINTER(PAINTSTRUCT))
EndPaint = _sig(user32, "EndPaint", W.BOOL, W.HWND, C.POINTER(PAINTSTRUCT))
FillRect = _sig(user32, "FillRect", C.c_int, W.HDC, LPRECT, HBRUSH)
Polygon = _sig(gdi32, "Polygon", W.BOOL, W.HDC, C.POINTER(POINT), C.c_int)
CreateSolidBrush = _sig(gdi32, "CreateSolidBrush", HBRUSH, W.COLORREF)
CreatePen = _sig(gdi32, "CreatePen", HPEN, C.c_int, C.c_int, W.COLORREF)
SelectObject = _sig(gdi32, "SelectObject", HGDIOBJ, W.HDC, HGDIOBJ)
DeleteObject = _sig(gdi32, "DeleteObject", W.BOOL, HGDIOBJ)
GetStockObject = _sig(gdi32, "GetStockObject", HGDIOBJ, C.c_int)
SetLayeredWindowAttributes = _sig(user32, "SetLayeredWindowAttributes", W.BOOL, W.HWND, W.COLORREF, W.BYTE, W.DWORD)

CreateMutexW = _sig(kernel32, "CreateMutexW", W.HANDLE, W.LPVOID, W.BOOL, W.LPCWSTR)
CloseHandle = _sig(kernel32, "CloseHandle", W.BOOL, W.HANDLE)
FindWindowW = _sig(user32, "FindWindowW", W.HWND, W.LPCWSTR, W.LPCWSTR)

try:
    SetProcessDpiAwarenessContext = _sig(user32, "SetProcessDpiAwarenessContext", W.BOOL, W.HANDLE)
except AttributeError:  # pragma: no cover - old Windows only
    SetProcessDpiAwarenessContext = None


def enable_dpi_awareness() -> None:
    if SetProcessDpiAwarenessContext is not None:
        try:
            if SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2):
                return
        except OSError:
            pass
    user32.SetProcessDPIAware()


def rect_tuple(rect: W.RECT) -> tuple[int, int, int, int]:
    return int(rect.left), int(rect.top), int(rect.right), int(rect.bottom)


def cursor_position() -> tuple[int, int]:
    pt = POINT()
    if GetCursorPos(C.byref(pt)):
        return int(pt.x), int(pt.y)
    return 0, 0


def window_class(hwnd: int) -> str:
    buf = C.create_unicode_buffer(256)
    GetClassNameW(hwnd, buf, len(buf))
    return buf.value


def window_text(hwnd: int) -> str:
    buf = C.create_unicode_buffer(1024)
    GetWindowTextW(hwnd, buf, len(buf))
    return buf.value


def is_touch_extra_info(extra_info: int) -> bool:
    """Distinguish touch from pen and ordinary mouse compatibility messages."""
    value = int(extra_info)
    touch_or_pen = (value & MOUSEEVENTF_MASK) == (MOUSEEVENTF_FROMTOUCH & MOUSEEVENTF_MASK)
    return touch_or_pen and bool(value & 0x80)
