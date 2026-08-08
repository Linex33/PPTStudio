from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _export_with_com(engine: str, pptx_path: str, out_dir: str) -> dict:
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    app = None
    presentation = None
    result: dict = {"ok": True, "engine": engine, "slides": 0, "images": []}
    try:
        prog_id = "PowerPoint.Application" if engine == "office" else "KWPP.Application"
        app = win32com.client.Dispatch(prog_id)
        try:
            app.Visible = False
        except Exception:
            pass
        presentation = app.Presentations.Open(
            str(Path(pptx_path).resolve()), True, False, False
        )
        for index in range(1, presentation.Slides.Count + 1):
            image_path = str(Path(out_dir) / f"slide_{index:02d}.png")
            presentation.Slides(index).Export(image_path, "PNG", 1280, 720)
            result["images"].append(image_path)
            result["slides"] = index
    finally:
        try:
            if presentation is not None:
                presentation.Close()
        except Exception:
            pass
        try:
            if app is not None:
                app.Quit()
        except Exception:
            pass
        pythoncom.CoUninitialize()
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pptx", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--engine", default="auto", choices=["auto", "office", "wps"])
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    engines = ["office", "wps"] if args.engine == "auto" else [args.engine]
    last_error: Exception | None = None
    for engine in engines:
        try:
            result = _export_with_com(engine, args.pptx, str(out_dir))
            result["engine"] = engine
            print(json.dumps(result, ensure_ascii=False))
            return 0
        except Exception as exc:
            last_error = exc
    print(json.dumps({"ok": False, "error": str(last_error)}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
