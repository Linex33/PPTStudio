from __future__ import annotations

import html
from pathlib import Path
from typing import Any, Callable

from .planner import DeckPlan
from .themes import get_theme
from .utils import atomic_write_text, ensure_dir

LogFn = Callable[[str], None]


def _escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def _chart_svg(categories: list[str], values: list[float]) -> str:
    if not categories or not values:
        return ""
    max_value = max(values) or 1
    bars = []
    for label, value in zip(categories, values):
        height = max(2.0, value / max_value * 170.0)
        bars.append(
            f'<div class="bar" style="height:{height:.1f}px">'
            f'<span class="bar-value">{value:g}</span>'
            f'<span class="bar-label">{_escape(label)}</span></div>'
        )
    return f'<div class="chart">{chr(10).join(bars)}</div>'


def _slide_html(plan: DeckPlan, index: int, page, theme: dict[str, Any]) -> str:
    bullets = "".join(f"<li>{_escape(b)}</li>" for b in page.bullets)
    chart = _chart_svg(page.chart.categories, page.chart.values) if page.chart else ""
    role = page.role if page.role in ("cover", "section", "chart", "closing") else "content"
    kicker = "Cover" if role == "cover" else ("Section" if role == "section" else "Closing" if role == "closing" else "Page")
    return f"""
<section class="slide role-{role}" data-theme="{_escape(theme['label'])}">
  <div class="slide-number">{index + 1:02d}</div>
  <div class="kicker">{kicker} · {index + 1:02d}</div>
  <div class="slide-body">
    <h2>{_escape(page.title)}</h2>
    <ul>{bullets}</ul>
    {chart}
  </div>
</section>"""


def generate_html(
    plan: DeckPlan,
    out_dir: Path,
    theme: str = "light",
    log: LogFn | None = None,
) -> Path:
    ensure_dir(out_dir)
    palette = get_theme(theme)
    slides = "".join(_slide_html(plan, i, page, palette) for i, page in enumerate(plan.pages))
    document = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_escape(plan.title)}</title>
<style>
:root {{
  --bg: {palette['bg']}; --fg: {palette['fg']}; --muted: {palette['muted']};
  --accent: {palette['accent']}; --accent2: {palette['accent2']};
  --card: {palette['card']}; --border: {palette['border']};
  --cover-bg: {palette['cover_bg']};
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--bg); color: var(--fg); font-family: "Microsoft YaHei", "Segoe UI", sans-serif; }}
.deck {{ width: 100vw; height: 100vh; overflow: hidden; }}
.slide {{
  position: absolute; inset: 0; display: none; align-items: stretch;
  justify-content: center; padding: 7vh 8vw; background: var(--card);
  border-bottom: 4px solid var(--accent);
}}
.slide.active {{ display: flex; }}
.slide-number {{ position: absolute; top: 5vh; right: 6vw; color: var(--muted); font-size: 14px; }}
.kicker {{ position: absolute; top: 5vh; left: 8vw; color: var(--accent); font-size: 13px; letter-spacing: 0.08em; }}
.slide-body {{ display: flex; flex-direction: column; justify-content: center; max-width: 1200px; width: 100%; }}
.role-cover {{ background: linear-gradient(135deg, var(--cover-bg), var(--card)); border-bottom-color: var(--accent2); }}
.role-cover .slide-body {{ text-align: center; align-items: center; }}
.role-cover h2 {{ font-size: clamp(34px, 6vw, 80px); color: var(--fg); }}
.role-section {{ border-left: 10px solid var(--accent); }}
.role-section h2 {{ font-size: clamp(30px, 5vw, 64px); }}
.role-closing {{ background: var(--cover-bg); text-align: center; }}
.role-closing .slide-body {{ align-items: center; }}
.role-closing h2 {{ font-size: clamp(30px, 5vw, 60px); }}
h2 {{ font-size: clamp(22px, 3.6vw, 46px); margin: 0 0 24px; color: var(--accent); }}
ul {{ font-size: clamp(15px, 1.8vw, 24px); line-height: 1.8; padding-left: 1.2em; max-width: 72ch; }}
li {{ margin: 8px 0; }}
.chart {{ display: flex; align-items: flex-end; gap: 14px; height: 210px; margin-top: 28px; }}
.bar {{ flex: 1; min-width: 0; position: relative; background: linear-gradient(180deg, var(--accent), var(--accent2)); border-radius: 6px 6px 0 0; }}
.bar-value {{ position: absolute; top: -26px; left: 0; right: 0; text-align: center; font-size: 12px; color: var(--muted); }}
.bar-label {{ position: absolute; bottom: -28px; left: 0; right: 0; text-align: center; font-size: 12px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.hint {{ position: fixed; bottom: 14px; right: 18px; color: var(--muted); font-size: 12px; }}
@media print {{
  .slide {{ position: relative; display: flex !important; page-break-after: always; width: 100vw; height: 100vh; }}
  .hint {{ display: none; }}
}}
</style>
</head>
<body data-theme="{_escape(theme)}">
<div class="deck">
{slides}
</div>
<div class="hint">← → 翻页</div>
<script>
const slides = document.querySelectorAll(".slide");
let current = 0;
function show(index) {{
  slides[current].classList.remove("active");
  current = (index + slides.length) % slides.length;
  slides[current].classList.add("active");
}}
slides[0].classList.add("active");
document.addEventListener("keydown", e => {{
  if (e.key === "ArrowRight" || e.key === " ") show(current + 1);
  if (e.key === "ArrowLeft") show(current - 1);
}});
</script>
</body>
</html>"""
    index_path = out_dir / "index.html"
    atomic_write_text(index_path, document)
    if log:
        log(f"HTML deck written: {index_path} ({len(plan.pages)} slides, theme={theme})")
    return index_path

