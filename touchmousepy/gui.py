"""Tkinter configurator for Touch Mouse Py."""
from __future__ import annotations

import logging
import os
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from . import __version__
from .config import APP_NAME, CONFIG_DIR, Settings, format_hotkey, save_settings
from .monitors import Monitor, enumerate_monitors, ordered_monitors
from .resources import application_icon
from .startup import set_run_at_startup

LOG = logging.getLogger(__name__)


class Configurator:
    def __init__(self, root: tk.Tk, engine, on_quit: Callable[[], None]) -> None:
        self.root = root
        self.engine = engine
        self.on_quit = on_quit
        self.settings = engine.get_settings()
        try:
            self.root.iconbitmap(default=str(application_icon()))
        except tk.TclError:
            LOG.warning("The application title-bar icon could not be loaded")
        self._device_rows: dict[str, dict] = {}
        self._mouse_rows: dict[str, dict] = {}
        self._monitor_rows: dict[str, Monitor] = {}
        self._recording_field = ""
        self._record_window: tk.Toplevel | None = None
        self._build_style()
        self._build_variables()
        self._build_ui()
        self._load_variables()
        self.refresh_monitors()
        self.refresh_devices()
        root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

    def _build_style(self) -> None:
        self.root.title(APP_NAME)
        self.root.geometry("900x720")
        self.root.minsize(780, 620)
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TFrame", background="#f4f6fa")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f4f6fa", foreground="#1c2637", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#ffffff", foreground="#1c2637", font=("Segoe UI", 10))
        style.configure("Hint.TLabel", background="#ffffff", foreground="#5d6879", font=("Segoe UI", 9))
        style.configure("Section.TLabel", background="#ffffff", foreground="#17233a", font=("Segoe UI Semibold", 12))
        style.configure("Header.TFrame", background="#17233a")
        style.configure("Header.TLabel", background="#17233a", foreground="#ffffff", font=("Segoe UI Semibold", 19))
        style.configure("SubHeader.TLabel", background="#17233a", foreground="#b9c6dc", font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI", 9), padding=(10, 6))
        style.configure("Active.TButton", foreground="#ffffff", background="#16865c")
        style.map("Active.TButton", background=[("active", "#11734e")])
        style.configure("Inactive.TButton", foreground="#ffffff", background="#bd3c46")
        style.map("Inactive.TButton", background=[("active", "#a42e38")])
        style.configure("TCheckbutton", background="#ffffff", foreground="#1c2637", font=("Segoe UI", 10))
        style.configure("TNotebook", background="#f4f6fa", borderwidth=0)
        style.configure("TNotebook.Tab", font=("Segoe UI", 9), padding=(13, 8))
        # Clam's built-in state map overrides selected-tab padding with smaller
        # values.  Normalize every interactive state so tabs keep one height.
        tab_padding = (13, 8)
        style.map(
            "TNotebook.Tab",
            padding=[("selected", tab_padding), ("active", tab_padding), ("!selected", tab_padding)],
        )
        style.configure("Treeview", font=("Segoe UI", 9), rowheight=26)
        style.configure("Treeview.Heading", font=("Segoe UI Semibold", 9))

    def _build_variables(self) -> None:
        s = self.settings
        self.vars = {
            "confine_mouse": tk.BooleanVar(value=s.confine_mouse),
            "move_windows_to_interaction": tk.BooleanVar(value=s.move_windows_to_interaction),
            "separate_mouse_touch": tk.BooleanVar(value=s.separate_mouse_touch),
            "return_focus_after_touch": tk.BooleanVar(value=s.return_focus_after_touch),
            "touch_unless_same_monitor": tk.BooleanVar(value=s.touch_unless_same_monitor),
            "instant_focus_after_touch": tk.BooleanVar(value=s.instant_focus_after_touch),
            "multi_mouse": tk.BooleanVar(value=s.multi_mouse),
            "multi_mouse_return_focus": tk.BooleanVar(value=s.multi_mouse_return_focus),
            "multi_mouse_unless_same_monitor": tk.BooleanVar(value=s.multi_mouse_unless_same_monitor),
            "hide_inactive_pointers": tk.BooleanVar(value=s.hide_inactive_pointers),
            "multi_keyboard": tk.BooleanVar(value=s.multi_keyboard),
            "run_at_startup": tk.BooleanVar(value=s.run_at_startup),
            "start_minimized": tk.BooleanVar(value=s.start_minimized),
        }
        self.switch_hotkey = tk.StringVar(value=s.switch_hotkey)
        self.toggle_hotkey = tk.StringVar(value=s.toggle_hotkey)
        self.status = tk.StringVar(value="Close this window to the tray to activate input capture.")

    def _build_ui(self) -> None:
        header = ttk.Frame(self.root, style="Header.TFrame", padding=(22, 17))
        header.pack(fill="x")
        title_box = ttk.Frame(header, style="Header.TFrame")
        title_box.pack(side="left", fill="x", expand=True)
        ttk.Label(title_box, text=APP_NAME, style="Header.TLabel").pack(anchor="w")
        ttk.Label(title_box, text="Independent touch, mouse, keyboard and monitor control for Windows", style="SubHeader.TLabel").pack(anchor="w", pady=(3, 0))
        self.active_button = ttk.Button(header, text="ON", width=10, command=self.toggle_active)
        self.active_button.pack(side="right", padx=(12, 0), pady=5)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=(14, 8))
        self.general_tab = self._tab("General")
        self.touch_tab = self._tab("Touchscreen")
        self.multi_tab = self._tab("Multi-device")
        self.devices_tab = self._tab("Devices & pairing")
        self.about_tab = self._tab("About")
        self._build_general()
        self._build_touch()
        self._build_multi()
        self._build_devices()
        self._build_about()

        footer = ttk.Frame(self.root, padding=(18, 4, 18, 14))
        footer.pack(fill="x")
        ttk.Label(footer, textvariable=self.status, wraplength=510, foreground="#536176").pack(side="left", fill="x", expand=True)
        ttk.Button(footer, text="Restore defaults", command=self.restore_defaults).pack(side="right", padx=5)
        ttk.Button(footer, text="Quit", command=self.on_quit).pack(side="right", padx=5)
        ttk.Button(footer, text="Close to tray", command=self.hide_to_tray).pack(side="right", padx=5)

    def _tab(self, title: str) -> ttk.Frame:
        outer = ttk.Frame(self.notebook)
        self.notebook.add(outer, text=title)
        card = ttk.Frame(outer, style="Card.TFrame", padding=20)
        card.pack(fill="both", expand=True)
        outer.card = card
        return outer

    def _build_general(self) -> None:
        card = self.general_tab.card
        # Two balanced columns keep the monitor list visible at 900×720.  The
        # previous single-column grid requested more height than the notebook
        # could provide, causing Tk to collapse the Treeview to one pixel.
        card.columnconfigure(0, weight=1, uniform="general_columns")
        card.columnconfigure(1, weight=1, uniform="general_columns")
        card.rowconfigure(0, weight=1)

        left = ttk.Frame(card, style="Card.TFrame", padding=(0, 0, 22, 0))
        left.grid(row=0, column=0, sticky="nsew")
        right = ttk.Frame(card, style="Card.TFrame", padding=(22, 0, 0, 0))
        right.grid(row=0, column=1, sticky="nsew")

        ttk.Label(left, text="General settings", style="Section.TLabel").pack(anchor="w", pady=(0, 12))
        self._check_pack(left, "Confine mouse to one monitor", "confine_mouse", "Use the monitor-switch shortcut to move between displays.", wrap=350)
        self._check_pack(left, "Open windows on clicked / touched monitor", "move_windows_to_interaction", "Applies to standard application windows; system dialogs may be excluded by Windows.", wrap=350)
        self._check_pack(left, "Start with Windows (current user)", "run_at_startup", "Adds a per-user Run registry entry; administrator rights are not required.", wrap=350)
        self._check_pack(left, "Start minimized in the system tray", "start_minimized", "Input capture starts immediately instead of opening this configurator.", wrap=350)
        ttk.Label(
            left,
            text="Close this configurator to the tray before testing input capture. The emergency shortcut remains available while capture is active.",
            style="Hint.TLabel", wraplength=350, justify="left",
        ).pack(anchor="w", fill="x", pady=(18, 0))

        ttk.Label(right, text="Global shortcuts", style="Section.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        self._hotkey_row(right, 1, "Switch monitor", self.switch_hotkey, "switch_hotkey", entry_width=16)
        self._hotkey_row(right, 2, "Emergency ON / OFF", self.toggle_hotkey, "toggle_hotkey", entry_width=16)
        ttk.Label(right, text="Keep at least one emergency shortcut configured.", style="Hint.TLabel", wraplength=350).grid(row=3, column=0, columnspan=3, sticky="w", pady=(2, 10))
        ttk.Separator(right).grid(row=4, column=0, columnspan=3, sticky="ew", pady=(2, 10))

        monitor_header = ttk.Frame(right, style="Card.TFrame")
        monitor_header.grid(row=5, column=0, columnspan=3, sticky="ew")
        ttk.Label(monitor_header, text="Monitor switching order", style="Section.TLabel").pack(side="left")
        ttk.Button(monitor_header, text="Refresh", command=self.refresh_monitors).pack(side="right")

        list_frame = ttk.Frame(right, style="Card.TFrame")
        list_frame.grid(row=6, column=0, columnspan=3, sticky="nsew", pady=(10, 8))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        self.monitor_tree = ttk.Treeview(list_frame, columns=("geometry", "state"), show="headings", height=5)
        self.monitor_tree.heading("geometry", text="Monitor")
        self.monitor_tree.heading("state", text="Switching")
        self.monitor_tree.column("geometry", width=245)
        self.monitor_tree.column("state", width=75, anchor="center")
        monitor_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.monitor_tree.yview)
        self.monitor_tree.configure(yscrollcommand=monitor_scroll.set)
        self.monitor_tree.grid(row=0, column=0, sticky="nsew")
        monitor_scroll.grid(row=0, column=1, sticky="ns")

        buttons = ttk.Frame(right, style="Card.TFrame")
        buttons.grid(row=7, column=0, columnspan=3, sticky="w")
        ttk.Button(buttons, text="Move up", command=lambda: self._move_monitor(-1)).pack(side="left", padx=(0, 5))
        ttk.Button(buttons, text="Move down", command=lambda: self._move_monitor(1)).pack(side="left", padx=5)
        ttk.Button(buttons, text="Include / exclude", command=self._toggle_monitor_excluded).pack(side="left", padx=5)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(6, weight=1)

    def _build_touch(self) -> None:
        card = self.touch_tab.card
        ttk.Label(card, text="Touchscreen independence", style="Section.TLabel").pack(anchor="w", pady=(0, 12))
        self._check_pack(card, "Separate mouse and touch", "separate_mouse_touch", "Restores the mouse pointer to its own last position after touch-generated mouse input.")
        self._check_pack(card, "Return window focus after touch", "return_focus_after_touch", "Keyboard and mouse input returns to the application used before the touchscreen interaction.")
        self._check_pack(card, "… unless touch and mouse are on the same monitor", "touch_unless_same_monitor", "Leaves focus where you touched when using your main monitor as a touchscreen.")
        self._check_pack(card, "Return focus instantly on touch release", "instant_focus_after_touch", "Otherwise focus returns when you next use a physical mouse or keyboard.")
        note = (
            "How it works\n\n"
            "Windows marks compatibility mouse messages produced by a touchscreen. The engine detects that signature, "
            "keeps a separate physical-mouse position, and restores it when touch is released. Applications still receive "
            "their normal touch or mouse-compatible input.\n\n"
            "For reliable operation, close this configurator to the tray before testing. Pen input is distinguished from touch."
        )
        label = ttk.Label(card, text=note, style="Hint.TLabel", wraplength=770, justify="left")
        label.pack(anchor="w", fill="x", pady=18)

    def _build_multi(self) -> None:
        card = self.multi_tab.card
        ttk.Label(card, text="Multiple mice", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        self._check_pack(card, "Enable independent mouse pointers (experimental)", "multi_mouse", "Raw Input tracks each device; inactive pointers are drawn as click-through overlays and the active mouse uses the native Windows pointer.")
        self._check_pack(card, "Return window focus when switching mice", "multi_mouse_return_focus", "Each mouse remembers its most recently focused top-level window.")
        self._check_pack(card, "… unless both pointers are on the same monitor", "multi_mouse_unless_same_monitor", "Avoids focus changes between mice being used on one display.")
        self._check_pack(card, "Hide inactive overlay pointers after five minutes", "hide_inactive_pointers", "Any movement or button press immediately reveals that device's pointer again.")
        ttk.Separator(card).pack(fill="x", pady=12)
        ttk.Label(card, text="Multiple keyboards", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        self._check_pack(card, "Enable per-keyboard window routing (experimental)", "multi_keyboard", "Pair keyboards with mice on the Devices tab, or make a keyboard window-assigned / non-assigned.")
        warning = (
            "Safety and compatibility: multi-device capture is suspended while this window is open. It starts only after "
            "you close to the tray. Use Alt+Shift+T (by default) to disable everything immediately. Simultaneous button or "
            "key input from several devices is serialized by Windows and is not suitable for mission-critical control."
        )
        ttk.Label(card, text=warning, style="Hint.TLabel", wraplength=770, foreground="#9a4e24").pack(anchor="w", fill="x", pady=12)

    def _build_devices(self) -> None:
        card = self.devices_tab.card
        header = ttk.Frame(card, style="Card.TFrame")
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(header, text="Connected input devices", style="Section.TLabel").pack(side="left")
        ttk.Button(header, text="Refresh", command=self.refresh_devices).pack(side="right")
        ttk.Label(card, text="Move or press a key on each device once if it is not listed yet. Select one keyboard and one mouse to create a pair.", style="Hint.TLabel", wraplength=760).pack(anchor="w", pady=(0, 10))
        panes = ttk.Panedwindow(card, orient="horizontal")
        panes.pack(fill="both", expand=True)
        keyboard_frame = ttk.Frame(panes, style="Card.TFrame")
        mouse_frame = ttk.Frame(panes, style="Card.TFrame")
        panes.add(keyboard_frame, weight=1)
        panes.add(mouse_frame, weight=1)
        ttk.Label(keyboard_frame, text="Keyboards", style="Card.TLabel").pack(anchor="w")
        ttk.Label(mouse_frame, text="Mice", style="Card.TLabel").pack(anchor="w")
        self.keyboard_tree = self._device_tree(keyboard_frame)
        self.mouse_tree = self._device_tree(mouse_frame)
        controls = ttk.Frame(card, style="Card.TFrame")
        controls.pack(fill="x", pady=10)
        ttk.Button(controls, text="Pair selected keyboard + mouse", command=lambda: self._assign_keyboard("mouse")).pack(side="left", padx=(0, 6))
        ttk.Button(controls, text="Window assigned", command=lambda: self._assign_keyboard("window")).pack(side="left", padx=6)
        ttk.Button(controls, text="Non-assigned", command=lambda: self._assign_keyboard("none")).pack(side="left", padx=6)
        ttk.Button(controls, text="Erase all", command=self._erase_assignments).pack(side="left", padx=6)
        self.assignment_tree = ttk.Treeview(card, columns=("keyboard", "mode", "mouse"), show="headings", height=6)
        for column, title, width in (("keyboard", "Keyboard", 340), ("mode", "Mode", 120), ("mouse", "Paired mouse", 300)):
            self.assignment_tree.heading(column, text=title)
            self.assignment_tree.column(column, width=width)
        self.assignment_tree.pack(fill="both", expand=True)

    def _build_about(self) -> None:
        card = self.about_tab.card
        ttk.Label(card, text=f"Touch Mouse Py {__version__}", style="Section.TLabel").pack(anchor="w", pady=(0, 12))
        text = (
            "A Python / Win32 recreation of the core Touch Mouse Tools workflow for Windows 10 and Windows 11.\n\n"
            "• Standard-library runtime: Tkinter + direct Win32 APIs\n"
            "• Low-level mouse and keyboard hooks\n"
            "• Raw Input device identification and routing\n"
            "• Per-monitor DPI-aware coordinates, including negative virtual-screen origins\n"
            "• Native system-tray icon and global shortcuts\n"
            "• Atomic JSON settings and per-user startup registration\n\n"
            "This project is independent and is not affiliated with or endorsed by Touch Mouse Tools or Adacel. "
            "Multi-device behavior is experimental and needs validation with your own hardware. Classic touch/mouse "
            "separation and monitor controls can be used without enabling either experimental option."
        )
        ttk.Label(card, text=text, style="Card.TLabel", wraplength=760, justify="left").pack(anchor="w", fill="x")
        ttk.Separator(card).pack(fill="x", pady=(18, 12))
        ttk.Label(card, text="Credits", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
        ttk.Label(card, text="Written by Doubao AI", style="Card.TLabel", font=("Segoe UI Semibold", 10)).pack(anchor="w")
        ttk.Label(card, text="Python implementation, Win32 integration, interface design, documentation and tests.", style="Hint.TLabel", wraplength=760).pack(anchor="w", pady=(2, 0))
        ttk.Button(card, text="Open settings folder", command=self._open_config_folder).pack(anchor="w", pady=18)
        ttk.Label(card, text=f"Settings: {CONFIG_DIR}", style="Hint.TLabel", wraplength=760).pack(anchor="w")

    def _check(self, parent, row: int, text: str, key: str, hint: str) -> None:
        ttk.Checkbutton(parent, text=text, variable=self.vars[key], command=self.save_from_gui).grid(row=row, column=0, columnspan=3, sticky="w", pady=(5, 0))
        ttk.Label(parent, text=hint, style="Hint.TLabel", wraplength=770).grid(row=row + 1, column=0, columnspan=3, sticky="w", padx=(25, 0), pady=(1, 5))

    def _check_pack(self, parent, text: str, key: str, hint: str, wrap: int = 770) -> None:
        ttk.Checkbutton(parent, text=text, variable=self.vars[key], command=self.save_from_gui).pack(anchor="w", pady=(5, 0))
        ttk.Label(parent, text=hint, style="Hint.TLabel", wraplength=wrap).pack(anchor="w", padx=(25, 0), pady=(1, 5))

    def _hotkey_row(self, parent, row: int, label: str, variable: tk.StringVar, field: str, entry_width: int = 28) -> None:
        ttk.Label(parent, text=label, style="Card.TLabel").grid(row=row, column=0, sticky="w", pady=5)
        ttk.Entry(parent, textvariable=variable, state="readonly", width=entry_width).grid(row=row, column=1, sticky="ew", padx=8, pady=5)
        ttk.Button(parent, text="Record shortcut", command=lambda: self.record_hotkey(field, variable)).grid(row=row, column=2, sticky="w", pady=5)

    def _device_tree(self, parent) -> ttk.Treeview:
        tree = ttk.Treeview(parent, columns=("label", "path"), show="headings", height=7, selectmode="browse")
        tree.heading("label", text="Device")
        tree.heading("path", text="Identifier")
        tree.column("label", width=185)
        tree.column("path", width=230)
        tree.pack(fill="both", expand=True, pady=(5, 0))
        return tree

    # --------------------------------------------------------------- settings
    def _load_variables(self) -> None:
        for key, variable in self.vars.items():
            variable.set(getattr(self.settings, key))
        self.switch_hotkey.set(format_hotkey(self.settings.switch_hotkey))
        self.toggle_hotkey.set(format_hotkey(self.settings.toggle_hotkey))
        self._update_active_button()

    def _update_active_button(self) -> None:
        self.active_button.configure(
            text="ON" if self.settings.active else "OFF",
            style="Active.TButton" if self.settings.active else "Inactive.TButton",
        )

    def save_from_gui(self) -> None:
        for key, variable in self.vars.items():
            setattr(self.settings, key, bool(variable.get()))
        self.settings.switch_hotkey = self.switch_hotkey.get()
        self.settings.toggle_hotkey = self.toggle_hotkey.get()
        try:
            save_settings(self.settings)
            set_run_at_startup(self.settings.run_at_startup)
            self.engine.update_settings(self.settings)
            self.status.set("Settings saved. Close to the tray to activate input capture.")
        except OSError as exc:
            LOG.exception("Could not save settings")
            self.status.set(f"Could not save settings: {exc}")

    def set_settings(self, settings: Settings) -> None:
        self.settings = settings.copy()
        self._load_variables()
        self.status.set(f"Touch Mouse Py is {'ON' if settings.active else 'OFF'}.")

    def toggle_active(self) -> None:
        self.engine.toggle_active()

    def restore_defaults(self) -> None:
        if not messagebox.askyesno(APP_NAME, "Restore all settings to their defaults? Device pairings and monitor ordering will be erased.", parent=self.root):
            return
        self.settings = Settings()
        self._load_variables()
        self.save_from_gui()
        self.refresh_monitors()
        self.refresh_assignments()

    # ---------------------------------------------------------------- monitors
    def refresh_monitors(self) -> None:
        monitors = enumerate_monitors()
        included = ordered_monitors(monitors, self.settings.monitor_order, self.settings.excluded_monitors)
        excluded = [monitor for monitor in monitors if monitor.name in self.settings.excluded_monitors]
        self.monitor_tree.delete(*self.monitor_tree.get_children())
        self._monitor_rows.clear()
        for index, monitor in enumerate(included + excluded):
            iid = str(index)
            self._monitor_rows[iid] = monitor
            state = "Excluded" if monitor.name in self.settings.excluded_monitors else str(included.index(monitor) + 1)
            self.monitor_tree.insert("", "end", iid=iid, values=(monitor.label, state))

    def _selected_monitor(self) -> Monitor | None:
        selection = self.monitor_tree.selection()
        return self._monitor_rows.get(selection[0]) if selection else None

    def _move_monitor(self, direction: int) -> None:
        selected = self._selected_monitor()
        if not selected or selected.name in self.settings.excluded_monitors:
            return
        monitors = ordered_monitors(enumerate_monitors(), self.settings.monitor_order, self.settings.excluded_monitors)
        names = [monitor.name for monitor in monitors]
        index = names.index(selected.name)
        destination = index + direction
        if not 0 <= destination < len(names):
            return
        names[index], names[destination] = names[destination], names[index]
        self.settings.monitor_order = names
        self.save_from_gui()
        self.refresh_monitors()

    def _toggle_monitor_excluded(self) -> None:
        selected = self._selected_monitor()
        if not selected:
            return
        excluded = set(self.settings.excluded_monitors)
        if selected.name in excluded:
            excluded.remove(selected.name)
        else:
            excluded.add(selected.name)
        self.settings.excluded_monitors = sorted(excluded)
        self.save_from_gui()
        self.refresh_monitors()

    # ----------------------------------------------------------------- devices
    def refresh_devices(self) -> None:
        devices = self.engine.device_snapshot()
        for tree, rows, kind in (
            (self.keyboard_tree, self._device_rows, "keyboard"),
            (self.mouse_tree, self._mouse_rows, "mouse"),
        ):
            tree.delete(*tree.get_children())
            rows.clear()
            for device in (item for item in devices if item["kind"] == kind):
                iid = str(len(rows))
                rows[iid] = device
                tree.insert("", "end", iid=iid, values=(device["label"], device["path"]))
        self.refresh_assignments()

    def _selected_device(self, tree, rows) -> dict | None:
        selection = tree.selection()
        return rows.get(selection[0]) if selection else None

    def _assign_keyboard(self, mode: str) -> None:
        keyboard = self._selected_device(self.keyboard_tree, self._device_rows)
        if not keyboard:
            self.status.set("Select a keyboard first.")
            return
        assignment = {"mode": mode, "mouse": ""}
        if mode == "mouse":
            mouse = self._selected_device(self.mouse_tree, self._mouse_rows)
            if not mouse:
                self.status.set("Select both a keyboard and a mouse to create a pair.")
                return
            assignment["mouse"] = mouse["path"]
        self.settings.keyboard_assignments[keyboard["path"]] = assignment
        self.save_from_gui()
        self.refresh_assignments()

    def _erase_assignments(self) -> None:
        self.settings.keyboard_assignments.clear()
        self.save_from_gui()
        self.refresh_assignments()

    def refresh_assignments(self) -> None:
        self.assignment_tree.delete(*self.assignment_tree.get_children())
        devices = {item["path"]: item["label"] for item in self.engine.device_snapshot()}
        for index, (keyboard, assignment) in enumerate(sorted(self.settings.keyboard_assignments.items())):
            mode = assignment.get("mode", "none")
            mouse_path = assignment.get("mouse", "")
            self.assignment_tree.insert("", "end", iid=str(index), values=(
                devices.get(keyboard, keyboard), {"mouse": "Paired mouse", "window": "Window assigned", "none": "Non-assigned"}.get(mode, mode),
                devices.get(mouse_path, mouse_path),
            ))

    # ------------------------------------------------------------------ hotkeys
    def record_hotkey(self, field: str, variable: tk.StringVar) -> None:
        if self._record_window:
            self._record_window.destroy()
        self._recording_field = field
        window = tk.Toplevel(self.root)
        self._record_window = window
        window.title("Record shortcut")
        window.resizable(False, False)
        window.transient(self.root)
        window.grab_set()
        frame = ttk.Frame(window, padding=24)
        frame.pack(fill="both", expand=True)
        label = ttk.Label(frame, text="Press the desired key combination…", font=("Segoe UI", 11))
        label.pack(pady=(0, 15))
        modifiers: set[str] = set()
        modifier_names = {
            "Control_L": "ctrl", "Control_R": "ctrl", "Shift_L": "shift", "Shift_R": "shift",
            "Alt_L": "alt", "Alt_R": "alt", "Win_L": "win", "Win_R": "win",
        }
        aliases = {"Prior": "pageup", "Next": "pagedown", "Return": "enter", "Escape": "escape"}

        def save_hotkey(text: str) -> None:
            variable.set(text)
            if field == "switch_hotkey":
                self.settings.switch_hotkey = text
            else:
                self.settings.toggle_hotkey = text
            self._record_window = None
            window.destroy()
            self.save_from_gui()

        def key_press(event) -> str:
            if event.keysym in modifier_names:
                modifiers.add(modifier_names[event.keysym])
                return "break"
            key = aliases.get(event.keysym, event.keysym).lower()
            if key == "escape" and not modifiers:
                self._record_window = None
                window.destroy()
                return "break"
            ordered = [name for name in ("ctrl", "shift", "alt", "win") if name in modifiers]
            save_hotkey("+".join(ordered + [key]))
            return "break"

        def key_release(event) -> str:
            if event.keysym in modifier_names:
                modifiers.discard(modifier_names[event.keysym])
            return "break"

        window.bind("<KeyPress>", key_press)
        window.bind("<KeyRelease>", key_release)
        ttk.Button(frame, text="Disable this shortcut", command=lambda: save_hotkey("none")).pack(side="left", padx=5)
        ttk.Button(frame, text="Cancel", command=window.destroy).pack(side="left", padx=5)
        window.focus_set()
        window.protocol("WM_DELETE_WINDOW", window.destroy)

    # ------------------------------------------------------------------ window
    def show(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.engine.set_config_open(True)
        self.refresh_devices()
        self.refresh_monitors()

    def hide_to_tray(self) -> None:
        self.save_from_gui()
        self.root.withdraw()
        self.engine.set_config_open(False)
        self.status.set("Running in the tray. Input capture is active when ON.")

    def _open_config_folder(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(CONFIG_DIR)  # type: ignore[attr-defined]
