"""Application lifetime and thread-safe engine/GUI event routing."""
from __future__ import annotations

import logging
import queue
import tkinter as tk
from tkinter import messagebox

from .config import Settings, load_settings, save_settings
from .engine import InputEngine
from .gui import Configurator

LOG = logging.getLogger(__name__)


class Application:
    def __init__(self, settings: Settings, minimized: bool = False) -> None:
        self.settings = settings
        self.minimized = minimized
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.root = tk.Tk()
        self.root.withdraw()
        self.engine = InputEngine(settings, lambda event, payload: self.events.put((event, payload)))
        self._quitting = False
        self.ui = Configurator(self.root, self.engine, self.quit)
        self.engine.start()
        self.root.after(80, self._poll_events)
        if minimized or settings.start_minimized:
            self.ui.hide_to_tray()
        else:
            self.ui.show()

    def run(self) -> None:
        try:
            self.root.mainloop()
        finally:
            self.engine.stop()

    def _poll_events(self) -> None:
        if self._quitting:
            return
        try:
            while True:
                event, payload = self.events.get_nowait()
                if event == "open":
                    self.ui.show()
                elif event == "quit":
                    self.quit()
                    return
                elif event == "settings" and isinstance(payload, Settings):
                    self.settings = payload
                    self.ui.set_settings(payload)
                elif event == "devices":
                    self.ui.refresh_devices()
                elif event in ("warning", "error"):
                    self.ui.status.set(str(payload))
                    if event == "error":
                        LOG.error("Engine error: %s", payload)
                    else:
                        LOG.warning("%s", payload)
        except queue.Empty:
            pass
        self.root.after(80, self._poll_events)

    def quit(self) -> None:
        if self._quitting:
            return
        self._quitting = True
        try:
            self.ui.save_from_gui()
        except Exception:
            LOG.exception("Could not save settings while quitting")
        self.engine.stop()
        self.root.destroy()


def run_application(settings: Settings | None = None, minimized: bool = False) -> int:
    settings = settings or load_settings()
    try:
        app = Application(settings, minimized)
    except Exception as exc:
        LOG.exception("Application startup failed")
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Touch Mouse Py", f"The Windows input engine could not start:\n\n{exc}")
            root.destroy()
        except Exception:
            pass
        return 1
    app.run()
    return 0
