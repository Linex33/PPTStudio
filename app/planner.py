from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable

import requests

from .sources import SourceDocument

LogFn = Callable[[str], None]


@dataclass
class ChartData:
    chart_type: str = "column"
    categories: list[str] = field(default_factory=list)
    series_name: str = "Value"
    values: list[float] = field(default_factory=list)


@dataclass
class DeckPage:
    title: str
    bullets: list[str] = field(default_factory=list)
    notes: str = ""
    narration: str = ""
    chart: ChartData | None = None
    role: str = "content"


@dataclass
class DeckPlan:
    title: str
    subtitle: str = ""
    pages: list[DeckPage] = field(default_factory=list)


def _section_title(line: str) -> bool:
    line = line.strip()
    if not line or len(line) > 48:
        return False
    if line.endswith(("。", ".", "，", ",", "：", ":")):
        return False
    return bool(re.match(r"^[#\d一二三四五六七八九十（(【\[][^\n]{2,}$", line))


def _extract_chart_from_text(text: str) -> ChartData | None:
    rows: list[tuple[str, float]] = []
    for line in text.splitlines():
        cells = [c.strip() for c in re.split(r"[|,\t，、\s]+", line) if c.strip()]
        if len(cells) >= 6 and len(cells) % 2 == 0:
            pairs: list[tuple[str, float]] = []
            valid = True
            for index in range(0, len(cells), 2):
                try:
                    value = float(cells[index + 1].replace(",", "").replace("%", ""))
                except ValueError:
                    valid = False
                    break
                pairs.append((cells[index][:24], value))
            if valid and len(pairs) >= 3:
                rows = pairs
                break
        elif len(cells) >= 2:
            try:
                value = float(cells[-1].replace(",", "").replace("%", ""))
            except ValueError:
                continue
            label = cells[0][:24]
            if label and label not in (c for c, _ in rows):
                rows.append((label, value))
        if len(rows) >= 8:
            break
    if len(rows) >= 3:
        return ChartData(
            categories=[label for label, _ in rows],
            values=[value for _, value in rows],
        )
    return None


def plan_heuristic(sources: list[SourceDocument]) -> DeckPlan:
    combined = "\n\n".join(doc.text for doc in sources)
    title = sources[0].title if sources else "Presentation"
    chunks = [c.strip() for c in re.split(r"\n{2,}", combined) if c.strip()]
    pages: list[DeckPage] = []

    cover = DeckPage(title=title, bullets=["Generated from local source material."])
    pages.append(cover)

    chart = _extract_chart_from_text(combined)
    if chart:
        pages.append(
            DeckPage(
                title="Key Numbers",
                bullets=["Extracted numeric data from the source."],
                chart=chart,
                role="chart",
            )
        )

    section: list[str] = []
    section_title = "Highlights"
    found_sections = False
    for chunk in chunks:
        lines = chunk.splitlines()
        first = lines[0].strip() if lines else ""
        if _section_title(first) and section:
            pages.append(DeckPage(title=section_title, bullets=section[:6], role="section"))
            section = []
            section_title = first
            found_sections = True
        else:
            section.extend(line.strip() for line in lines if line.strip())
        if len(pages) >= 7:
            break
    if section and len(pages) < 9:
        pages.append(DeckPage(title=section_title, bullets=section[:6]))

    if not found_sections:
        bullet_pool = []
        for chunk in chunks[:10]:
            bullet_pool.extend(line.strip() for line in chunk.splitlines() if line.strip())
        fallback_titles = ["Overview", "Key Points", "Details", "Closing Summary"]
        offset = 0
        for fallback_title in fallback_titles:
            if len(pages) >= 5:
                break
            bullets = bullet_pool[offset : offset + 6]
            if not bullets:
                bullets = ["No structured content detected."]
            pages.append(DeckPage(title=fallback_title, bullets=bullets))
            offset += 6

    pages = pages[:8]
    if len(pages) == 1:
        pages.append(DeckPage(title="Overview", bullets=["No structured content detected."]))

    if pages:
        pages[0].role = "cover"
        pages[-1].role = "closing"

    for index, page in enumerate(pages):
        page.notes = f"Slide {index + 1}: {page.title}"
        page.narration = page.title + ". " + " ".join(page.bullets[:3])

    return DeckPlan(title=title, subtitle="Portable local draft", pages=pages)


def _clean_llm_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("LLM response did not contain JSON")
    return json.loads(text[start : end + 1])


def _pages_from_llm(data: dict[str, Any]) -> list[DeckPage]:
    pages: list[DeckPage] = []
    for raw in data.get("pages", [])[:12]:
        chart = None
        chart_raw = raw.get("chart")
        if isinstance(chart_raw, dict) and chart_raw.get("categories") and chart_raw.get("values"):
            try:
                chart = ChartData(
                    chart_type=chart_raw.get("chart_type", "column"),
                    categories=[str(c) for c in chart_raw["categories"]],
                    series_name=str(chart_raw.get("series_name", "Value")),
                    values=[float(v) for v in chart_raw["values"]],
                )
            except (TypeError, ValueError):
                chart = None
        role = "chart" if chart else ("cover" if not pages else "content")
        pages.append(
            DeckPage(
                title=str(raw.get("title", "Untitled"))[:80],
                bullets=[str(b)[:240] for b in raw.get("bullets", [])[:8]],
                notes=str(raw.get("notes", "")),
                narration=str(raw.get("narration", "")),
                chart=chart,
                role=role,
            )
        )
    if not pages:
        raise ValueError("LLM returned no pages")
    pages[0].role = "cover"
    pages[-1].role = "closing"
    return pages


def plan_with_llm(
    sources: list[SourceDocument],
    llm_config: dict[str, Any],
    output_format: str,
    log: LogFn | None = None,
) -> DeckPlan:
    providers = list(llm_config.get("providers", []))
    if not providers:
        base_url = llm_config.get("base_url", "").rstrip("/")
        api_key = llm_config.get("api_key", "")
        model = str(llm_config.get("model", "gpt-4.1-mini"))
        if not base_url or not api_key:
            raise RuntimeError("LLM is enabled but base_url/api_key is empty")
        providers.append(
            {
                "name": "primary",
                "base_url": base_url,
                "api_key": api_key,
                "model": model,
                "timeout_seconds": float(llm_config.get("timeout_seconds", 120)),
            }
        )
        for fallback_model in llm_config.get("fallback_models", []):
            providers.append(
                {
                    "name": "fallback",
                    "base_url": base_url,
                    "api_key": api_key,
                    "model": str(fallback_model),
                    "timeout_seconds": float(llm_config.get("timeout_seconds", 120)),
                }
            )
    if not providers:
        raise RuntimeError("LLM is enabled but no providers are configured")

    combined = "\n\n".join(doc.text for doc in sources)
    combined = combined[:80000]
    system = (
        "You turn source material into a presentation plan. "
        "Return strict JSON only: "
        '{"title": "...", "subtitle": "...", "pages": ['
        '{"title": "...", "bullets": ["..."], "notes": "...", "narration": "...", "chart": null}'
        "]}. "
        "Use 5-10 pages. If the source has a numeric table, add one chart page "
        'with chart: {"chart_type": "column", "categories": [...], "series_name": "...", "values": [...]}. '
        "Write in the same language as the source."
    )
    user = f"Output format: {output_format}\n\nSource:\n{combined}"

    last_error: Exception | None = None
    for provider in providers:
        model = str(provider.get("model", "gpt-4.1-mini"))
        base_url = str(provider.get("base_url", "")).rstrip("/")
        api_key = str(provider.get("api_key", ""))
        name = str(provider.get("name", model))
        if not base_url or not api_key:
            last_error = RuntimeError(f"Provider {name} is missing base_url/api_key")
            continue
        try:
            response = requests.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "temperature": 0.4,
                },
                timeout=float(provider.get("timeout_seconds", 120)),
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            plan_data = _clean_llm_json(content)
            if log:
                log(f"LLM returned {len(plan_data.get('pages', []))} pages using {name} ({model})")
            return DeckPlan(
                title=str(plan_data.get("title", "Presentation"))[:120],
                subtitle=str(plan_data.get("subtitle", "")),
                pages=_pages_from_llm(plan_data),
            )
        except Exception as exc:
            last_error = exc
            if log:
                log(f"LLM provider {name} ({model}) failed: {exc}")
    raise RuntimeError(f"All LLM models failed: {last_error}")


def build_plan(
    sources: list[SourceDocument],
    llm_config: dict[str, Any] | None,
    output_format: str,
    log: LogFn | None = None,
) -> DeckPlan:
    if llm_config and llm_config.get("enabled"):
        try:
            return plan_with_llm(sources, llm_config, output_format, log)
        except Exception as exc:
            if log:
                log(f"LLM planning failed ({exc}); falling back to local heuristic")
    return plan_heuristic(sources)
