"""Locate bundled application assets in source and PyInstaller builds."""
from __future__ import annotations

import sys
from pathlib import Path


def asset_path(filename: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = Path(getattr(sys, "_MEIPASS"))
    else:
        base = Path(__file__).resolve().parent.parent
    return base / "assets" / filename


def application_icon() -> Path:
    return asset_path("touchmousepy.ico")
