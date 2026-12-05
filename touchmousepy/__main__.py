"""Command-line entry point: python -m touchmousepy [--minimized|--safe-mode]."""
from __future__ import annotations

import argparse
import ctypes as C
import logging
import sys
from logging.handlers import RotatingFileHandler

from . import win32 as w
from .app import run_application
from .config import CONFIG_DIR, LOG_PATH, Settings, load_settings, save_settings
from .engine import HOST_CLASS, MSG_OPEN

_MUTEX_HANDLE = None


def configure_logging() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=2, encoding="utf-8"),
            logging.StreamHandler(sys.stderr),
        ],
    )


def _single_instance() -> bool:
    """Return False when another live instance was asked to open instead."""
    global _MUTEX_HANDLE
    _MUTEX_HANDLE = w.CreateMutexW(None, False, r"Local\TouchMousePy.SingleInstance")
    if _MUTEX_HANDLE and C.get_last_error() == w.ERROR_ALREADY_EXISTS:
        existing = w.FindWindowW(HOST_CLASS, None)
        if existing:
            w.PostMessageW(existing, MSG_OPEN, 0, 0)
            return False
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="touchmousepy", description="Independent touch, mouse, keyboard and monitor controls for Windows.")
    parser.add_argument("--minimized", action="store_true", help="Start in the notification area without opening the configurator.")
    parser.add_argument("--safe-mode", action="store_true", help="Start with all input capture disabled; GUI and tray remain available.")
    args = parser.parse_args(argv)
    configure_logging()
    w.enable_dpi_awareness()
    if not _single_instance():
        return 0
    settings = load_settings()
    if args.safe_mode:
        settings.active = False
        settings.multi_mouse = False
        settings.multi_keyboard = False
        try:
            save_settings(settings)
        except OSError:
            logging.exception("Could not persist safe-mode settings")
    try:
        return run_application(settings, args.minimized)
    finally:
        if _MUTEX_HANDLE:
            w.CloseHandle(_MUTEX_HANDLE)


if __name__ == "__main__":
    raise SystemExit(main())
