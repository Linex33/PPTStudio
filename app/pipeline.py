from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .audio import generate_narration
from .config import OUTPUT_DIR, ensure_runtime_dirs
from .html_generator import generate_html
from .planner import build_plan
from .pptx_generator import generate_pptx
from .qa import render_pptx_previews
from .sources import load_sources
from .utils import atomic_write_text, ensure_dir, slugify, timestamp

LogFn = Callable[[str], None]
ProgressFn = Callable[[int], None]


@dataclass
class GenerationRequest:
    project_name: str = "My Deck"
    inputs: list[str] = field(default_factory=list)
    direct_text: str = ""
    output_format: str = "html"  # html | pptx
    theme: str = "light"
    use_llm: bool = False
    native_charts: bool = True
    include_notes: bool = True
    generate_narration: bool = False
    render_preview: bool = True


def run(
    request: GenerationRequest,
    config: dict[str, Any],
    log: LogFn = print,
    progress: ProgressFn | None = None,
) -> dict[str, Any]:
    ensure_runtime_dirs()
    if progress:
        progress(2)

    slug = slugify(request.project_name)
    out_root = OUTPUT_DIR / f"{slug}_{timestamp()}"
    ensure_dir(out_root)
    log(f"Output directory: {out_root}")

    log("Converting input sources...")
    sources = load_sources(request.inputs, request.direct_text, log)
    if not sources:
        raise RuntimeError("No input sources provided")
    if progress:
        progress(18)

    log("Building presentation plan...")
    plan = build_plan(
        sources,
        config.get("llm") if request.use_llm else None,
        request.output_format,
        log,
    )
    if progress:
        progress(38)

    result: dict[str, Any] = {
        "project": slug,
        "output_dir": str(out_root),
        "format": request.output_format,
        "slides": len(plan.pages),
        "files": [],
    }

    if request.output_format == "html":
        html_dir = out_root / "ppt"
        index_path = generate_html(plan, html_dir, request.theme, log)
        result["files"].append(str(index_path))
        result["preview"] = str(index_path)
    else:
        pptx_path = out_root / f"{slug}.pptx"
        options = {
            "native_charts": request.native_charts,
            "include_notes": request.include_notes,
        }
        generate_pptx(
            plan,
            pptx_path,
            options,
            template_path=str(config.get("template", {}).get("pptx_path", "")),
            theme=request.theme,
            log=log,
        )
        result["files"].append(str(pptx_path))

        if request.generate_narration:
            narration_config = config.get("narration", {})
            audio_files = generate_narration(
                plan,
                out_root / "audio",
                voice=narration_config.get("voice", "zh-CN-XiaoxiaoNeural"),
                rate=narration_config.get("rate", "+0%"),
                log=log,
            )
            result["audio"] = [str(path) for path in audio_files]

        if request.render_preview:
            qa_config = config.get("qa", {})
            preview_dir = out_root / "preview"
            images = render_pptx_previews(
                pptx_path,
                preview_dir,
                engine=str(qa_config.get("engine", "auto")),
                timeout_seconds=int(qa_config.get("timeout_seconds", 180)),
                log=log,
            )
            result["preview"] = str(preview_dir)
            result["preview_images"] = [str(path) for path in images]

    if progress:
        progress(96)

    report_path = out_root / "report.json"
    atomic_write_text(report_path, json.dumps(result, ensure_ascii=False, indent=2))
    result["report"] = str(report_path)
    if progress:
        progress(100)
    log("Generation finished.")
    return result
