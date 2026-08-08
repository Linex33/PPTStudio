from __future__ import annotations

from pathlib import Path
from typing import Callable

from .planner import DeckPlan
from .utils import ensure_dir

LogFn = Callable[[str], None]


def generate_narration(
    plan: DeckPlan,
    out_dir: Path,
    voice: str = "zh-CN-XiaoxiaoNeural",
    rate: str = "+0%",
    log: LogFn | None = None,
) -> list[Path]:
    try:
        import edge_tts
    except ImportError:
        raise RuntimeError(
            "edge-tts is not installed; run: pip install -r requirements.txt"
        )

    ensure_dir(out_dir)
    audio_files: list[Path] = []
    for index, page in enumerate(plan.pages, start=1):
        text = (page.narration or page.notes or page.title).strip()
        if not text:
            continue
        output = out_dir / f"slide_{index:02d}.mp3"
        if log:
            log(f"Synthesizing narration for slide {index}")
        import asyncio

        async def _save() -> None:
            communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
            await communicate.save(str(output))

        asyncio.run(_save())
        audio_files.append(output)
    if log:
        log(f"Generated {len(audio_files)} narration audio file(s)")
    return audio_files

