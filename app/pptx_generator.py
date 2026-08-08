from __future__ import annotations

from pathlib import Path
from typing import Callable

from .planner import DeckPlan
from .themes import get_theme
from .utils import ensure_dir

LogFn = Callable[[str], None]


def _layout_by_name(presentation, names: list[str], fallback_index: int):
    for layout in presentation.slide_layouts:
        if layout.name in names:
            return layout
    return presentation.slide_layouts[fallback_index]


def _layout_for_role(presentation, role: str):
    mapping = {
        "cover": (["Title Slide", "标题幻灯片"], 0),
        "section": (["Section Header", "节标题"], 2),
        "chart": (["Title Only", "仅标题"], 5),
        "closing": (["Title Slide", "标题幻灯片"], 0),
    }
    names, fallback = mapping.get(role, (["Title and Content", "标题和内容"], 1))
    return _layout_by_name(presentation, names, fallback)


def _set_slide_background(slide, hex_color: str) -> None:
    try:
        from pptx.dml.color import RGBColor

        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor.from_string(hex_color.lstrip("#"))
    except Exception:
        pass


def generate_pptx(
    plan: DeckPlan,
    out_path: Path,
    options: dict,
    template_path: str = "",
    theme: str = "light",
    log: LogFn | None = None,
) -> Path:
    try:
        from pptx import Presentation
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE
        from pptx.util import Inches
    except ImportError:
        raise RuntimeError(
            "python-pptx is not installed; run: pip install -r requirements.txt"
        )

    ensure_dir(out_path.parent)
    if template_path and Path(template_path).exists():
        presentation = Presentation(str(template_path))
        if log:
            log(f"Using template: {template_path}")
    else:
        presentation = Presentation()
        presentation.slide_width = Inches(13.333)
        presentation.slide_height = Inches(7.5)

    palette = get_theme(theme)

    for index, page in enumerate(plan.pages):
        use_chart = bool(page.chart and options.get("native_charts"))
        role = page.role
        if use_chart:
            role = "chart"
        slide = presentation.slides.add_slide(_layout_for_role(presentation, role))

        if role in ("cover", "section", "closing"):
            _set_slide_background(slide, palette["cover_bg"])

        if slide.shapes.title:
            slide.shapes.title.text = page.title

        if use_chart and page.chart:
            chart_data = CategoryChartData()
            chart_data.categories = page.chart.categories
            chart_data.add_series(page.chart.series_name, page.chart.values)
            slide.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED,
                Inches(1.0),
                Inches(1.9),
                Inches(11.3),
                Inches(4.7),
                chart_data,
            )
        elif not use_chart and page.bullets:
            body = None
            for placeholder in slide.placeholders:
                if placeholder.placeholder_format.idx != 0:
                    body = placeholder
                    break
            if body is not None:
                frame = body.text_frame
                frame.clear()
                for bullet_index, bullet in enumerate(page.bullets):
                    paragraph = frame.paragraphs[0] if bullet_index == 0 else frame.add_paragraph()
                    paragraph.text = bullet
                    paragraph.level = 0

        if options.get("include_notes"):
            try:
                slide.notes_slide.notes_text_frame.text = page.notes or page.title
            except Exception:
                pass

    presentation.save(str(out_path))
    if log:
        log(f"PPTX written: {out_path} ({len(plan.pages)} slides)")
    return out_path
