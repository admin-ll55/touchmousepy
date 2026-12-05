# Touch Mouse Py

A Windows Python recreation of the core **Touch Mouse Tools** workflow. It uses `tkinter` for the configurator and direct Win32 APIs through `ctypes`; there are **no third-party runtime packages**.

> This is an independent project, not the original Touch Mouse Tools application and not affiliated with its developer or Adacel.

## Implemented features

### Classic / general

- Separates touchscreen-generated mouse input from the physical mouse position.
- Returns window focus after touch, either immediately on release or on the next physical mouse/keyboard action.
- Optional same-monitor focus exception.
- Confines the physical pointer to one monitor and cycles monitors with a configurable shortcut.
- Optional monitor ordering and exclusions.
- Opens/restores standard application windows on the last clicked or touched monitor.
- Native notification-area icon with Open, Enable/Disable and Quit.
- Configurable global emergency toggle (default **Alt+Shift+T**) and monitor switch (default **Alt+Q**).
- Starts minimized and/or starts with Windows for the current user.
- Atomic JSON settings, single-instance behavior and rotating logs.

### Experimental multi-device mode

- Raw Input identification of individual mice and keyboards.
- Independent saved coordinates for each mouse.
- Click-through overlay pointers for inactive mice; the active mouse uses the normal Windows pointer.
- Per-mouse window-focus memory and monitor confinement.
- Keyboard-to-mouse pairing, window-assigned keyboards and non-assigned keyboards.
- Five-minute inactivity hiding for inactive overlay pointers.

**Multi-device mode needs validation with your hardware.** It serializes synthetic input through Windows, so it does not provide truly simultaneous independent user sessions and must not be used for mission-critical control. Touch drivers, remote-desktop software, games and accessibility tools can change Raw Input behavior.

## Requirements

- Windows 10 or Windows 11, 64-bit recommended.
- Python 3.10 or newer from [python.org](https://python.org), including the optional **Tcl/Tk and IDLE** feature.
- No packages are needed just to run the source.

Some embedded/portable Python distributions contain `tkinter.py` but omit the actual Tcl/Tk scripts. This application needs a complete GUI runtime, not just the Python module.

## Run

Open a terminal in this folder:

```powershell
python -m touchmousepy
```

You can also use either launcher:

```powershell
python test_main.py
.\run_windows.bat
```

The configurator opens initially. **Close it to the tray to activate input capture.** While it is open, low-level capture and multi-device routing are suspended so you cannot accidentally lose control of the configuration window.

Useful command-line modes:

```powershell
# Start directly in the notification area
python -m touchmousepy --minimized

# Start with all capture disabled; useful after changing hardware or settings
python -m touchmousepy --safe-mode
```

If input ever behaves unexpectedly, press **Alt+Shift+T**. You can also right-click the tray icon and choose Disable, or end the application from Task Manager as a final fallback.

## Typical setup

1. Start with both experimental multi-device options off.
2. On the **Touchscreen** tab, keep “Separate mouse and touch” enabled.
3. Close to the tray and test a touch followed by physical mouse movement and typing.
4. Enable monitor confinement and test **Alt+Q**.
5. Only then enable multi-mouse or multi-keyboard mode. Move/press each device once so it appears on **Devices & pairing**.
6. Pair a keyboard with a mouse, or mark it Window assigned / Non-assigned.

## Settings and logs

Files are stored under:

```text
%APPDATA%\TouchMousePy\
├── config.json
├── touchmousepy.log
├── touchmousepy.log.1
└── touchmousepy.log.2
```

The “Start with Windows” option writes only the current user's `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\TouchMousePy` value. It does not install a service or require administrator rights.

Windows security boundaries still apply: input sent to an elevated application from a non-elevated process may be blocked. The secure desktop and UAC prompts are outside the application's control.

## Test

```powershell
python -m unittest discover -s tests -v
```

Or run:

```powershell
.\run_tests.bat
```

The suite covers settings round-trips and corruption recovery, hotkey parsing, negative monitor coordinates, monitor ordering, touch-versus-pen signatures, native structure alignment, and a real Win32 hook/tray start-stop smoke test.

## Build a standalone Windows executable

A complete Python installation is still required on the build machine. The output executable does not require Python on the target machine.

```powershell
.\build_windows.bat
```

The script installs PyInstaller as a **build-only dependency** and creates:

```text
dist\TouchMousePy\TouchMousePy.exe
```

Distribute that whole folder. Test the packaged executable with `--safe-mode` before enabling multi-device capture.

## Project layout

```text
touchmousepy/
├── __main__.py     CLI, logging, single instance
├── app.py          GUI/engine lifetime and event queue
├── config.py       Dataclass settings and hotkey parser
├── cursors.py      Native click-through pointer overlays
├── devices.py      Raw Input device identity/state
├── engine.py       Hooks, Raw Input, touch, focus, tray and monitors
├── gui.py          Tkinter configurator
├── monitors.py     Per-monitor DPI-aware geometry
├── resources.py    Source / PyInstaller asset resolution
├── startup.py      Current-user Run registry entry
└── win32.py        Typed ctypes declarations
assets/
├── touchmousepy.ico  Multi-size tray, title-bar and executable icon
└── touchmousepy.png  Original generated icon artwork
tests/              Unit and Windows integration tests
```

## Important platform limitations

- Touch separation detects Windows touch-generated **compatibility mouse messages**. Applications using exclusive touch/pointer input or custom HID drivers may need per-application testing.
- Window placement is best-effort for normal top-level windows. System windows, tool windows and several shell window classes are deliberately excluded.
- Independent pointers are overlays for inactive devices plus the native pointer for the active device. This is not the same as native Windows multi-session or multi-seat support.
- Simultaneous physical input is serialized by the Windows input pipeline. Anti-cheat systems and full-screen games may reject hooks or synthetic input; do not use this utility to bypass those controls.
- Only the classic path has hardware-independent automated coverage. Actual multi-touch panels and multiple physical mice/keyboards require manual validation.
