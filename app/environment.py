from __future__ import annotations

import importlib.util
import os
import shutil
import sys
from pathlib import Path

from .config import APP_ROOT


def find_edge() -> str | None:
    candidates = [
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("ProgramFiles", "")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Edge/Application/msedge.exe",
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return shutil.which("msedge.exe")


def find_office_powerpoint() -> str | None:
    candidates = [
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft Office/root/Office16/POWERPNT.EXE",
        Path(os.environ.get("ProgramFiles", "")) / "Microsoft Office/root/Office16/POWERPNT.EXE",
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft Office/Office16/POWERPNT.EXE",
        Path(os.environ.get("ProgramFiles", "")) / "Microsoft Office/Office16/POWERPNT.EXE",
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return shutil.which("POWERPNT.EXE")


def find_wps_presentation() -> str | None:
    wps_dirs = [
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Kingsoft/WPS Office",
        Path(os.environ.get("ProgramFiles", "")) / "Kingsoft/WPS Office",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Kingsoft/WPS Office",
    ]
    for base in wps_dirs:
        if not base.exists():
            continue
        for exe in ("wpp.exe", "wps.exe"):
            hit = next(base.rglob(exe), None)
            if hit:
                return str(hit)
    return shutil.which("wpp.exe") or shutil.which("wps.exe")


def detect_presentation_apps() -> dict[str, bool]:
    return {
        "office": find_office_powerpoint() is not None,
        "wps": find_wps_presentation() is not None,
        "edge": find_edge() is not None,
    }


def check_runtime() -> dict[str, object]:
    def available(name: str) -> bool:
        return importlib.util.find_spec(name) is not None

    return {
        "python": sys.version.split()[0],
        "PySide6": available("PySide6"),
        "python-pptx": available("pptx"),
        "python-docx": available("docx"),
        "openpyxl": available("openpyxl"),
        "pdfplumber": available("pdfplumber"),
        "requests": available("requests"),
        "edge-tts": available("edge_tts"),
        "win32com": available("win32com"),
        "apps": detect_presentation_apps(),
        "root": str(APP_ROOT),
    }

