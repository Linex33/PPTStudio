from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Callable

LogFn = Callable[[str], None]


def render_pptx_previews(
    pptx_path: Path,
    out_dir: Path,
    engine: str = "auto",
    timeout_seconds: int = 180,
    log: LogFn | None = None,
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    worker = Path(__file__).resolve().parent / "qa_worker.py"
    command = [
        sys.executable,
        str(worker),
        "--pptx",
        str(pptx_path),
        "--out",
        str(out_dir),
        "--engine",
        engine,
    ]
    if log:
        log(f"Rendering preview with Office/WPS COM: {pptx_path.name}")
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired:
        if log:
            log("Preview rendering timed out; the Office/WPS process may need attention")
        return []

    stdout = completed.stdout.strip()
    if not stdout:
        if log:
            log(f"Preview renderer produced no output (exit {completed.returncode})")
        return []
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        if log:
            log(f"Preview renderer output was not JSON: {stdout[:200]}")
        return []
    if not data.get("ok", True) or data.get("error"):
        if log:
            log(f"Preview renderer failed: {data.get('error')}")
        return []
    images = [Path(item) for item in data.get("images", []) if Path(item).exists()]
    if log:
        log(f"Rendered {len(images)} preview image(s) with {data.get('engine')}")
    return images

