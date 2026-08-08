from __future__ import annotations

import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6 import __file__ as _pyside6_init

_pyside6_root = Path(_pyside6_init).resolve().parent
os.environ.setdefault(
    "QT_QPA_PLATFORM_PLUGIN_PATH",
    str(_pyside6_root / "plugins" / "platforms"),
)
os.environ.setdefault("QT_PLUGIN_PATH", str(_pyside6_root / "plugins"))

from PySide6.QtWidgets import QApplication

from app.config import ensure_runtime_dirs
from app.window import MainWindow


def main() -> int:
    ensure_runtime_dirs()
    app = QApplication(sys.argv)
    app.setApplicationName("Portable PPT Studio")
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    if os.environ.get("PPTSTUDIO_SMOKE") == "1":
        print("GUI_INIT_OK")
        return 0
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
