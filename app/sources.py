from __future__ import annotations

import html.parser
import re
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import requests

from .utils import read_text_any_encoding, truncate_text

LogFn = Callable[[str], None]


class UnsupportedFormatError(RuntimeError):
    pass


@dataclass
class SourceDocument:
    title: str
    text: str
    kind: str
    path: str = ""
    meta: dict = field(default_factory=dict)


class _TextExtractor(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        if tag in ("p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)

    def text(self) -> str:
        value = "".join(self.parts)
        value = re.sub(r"[ \t]+", " ", value)
        value = re.sub(r"\n{3,}", "\n\n", value)
        return value.strip()


def strip_html(raw: str) -> str:
    parser = _TextExtractor()
    parser.feed(raw)
    return parser.text()


def _load_text_file(path: Path, log: LogFn | None = None) -> SourceDocument:
    text = read_text_any_encoding(path)
    if log:
        log(f"Loaded text file: {path.name}")
    return SourceDocument(title=path.stem, text=truncate_text(text), kind="text", path=str(path))


def _load_html_file(path: Path, log: LogFn | None = None) -> SourceDocument:
    text = strip_html(read_text_any_encoding(path))
    if log:
        log(f"Loaded HTML file: {path.name}")
    return SourceDocument(title=path.stem, text=truncate_text(text), kind="html", path=str(path))


def _load_pdf(path: Path, log: LogFn | None = None) -> SourceDocument:
    try:
        import pdfplumber
    except ImportError:
        raise UnsupportedFormatError("pdfplumber is not installed; run: pip install -r requirements.txt")

    parts: list[str] = []
    with pdfplumber.open(str(path)) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            text = page.extract_text() or ""
            if text.strip():
                parts.append(text)
            for table in page.extract_tables() or []:
                if table:
                    parts.append(_table_to_markdown(table))
    if log:
        log(f"Loaded PDF: {path.name} ({page_count} pages)")
    return SourceDocument(title=path.stem, text=truncate_text("\n\n".join(parts)), kind="pdf", path=str(path))


def _load_docx(path: Path, log: LogFn | None = None) -> SourceDocument:
    try:
        import docx
    except ImportError:
        raise UnsupportedFormatError("python-docx is not installed; run: pip install -r requirements.txt")

    document = docx.Document(str(path))
    parts: list[str] = []
    for para in document.paragraphs:
        if para.text.strip():
            parts.append(para.text)
    for table in document.tables:
        rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
        parts.append(_table_to_markdown(rows))
    if log:
        log(f"Loaded Word document: {path.name}")
    return SourceDocument(title=path.stem, text=truncate_text("\n\n".join(parts)), kind="docx", path=str(path))


def _load_xlsx(path: Path, log: LogFn | None = None) -> SourceDocument:
    try:
        import openpyxl
    except ImportError:
        raise UnsupportedFormatError("openpyxl is not installed; run: pip install -r requirements.txt")

    workbook = openpyxl.load_workbook(str(path), data_only=True, read_only=True)
    parts: list[str] = []
    for sheet in workbook.worksheets:
        parts.append(f"## Sheet: {sheet.title}")
        rows: list[list[str]] = []
        for row in sheet.iter_rows(values_only=True):
            values = ["" if v is None else str(v).strip() for v in row]
            if any(values):
                rows.append(values)
            if len(rows) >= 5000:
                break
        if rows:
            parts.append(_table_to_markdown(rows))
    if log:
        log(f"Loaded Excel workbook: {path.name}")
    return SourceDocument(title=path.stem, text=truncate_text("\n\n".join(parts)), kind="xlsx", path=str(path))


def _table_to_markdown(rows: list[list[str]]) -> str:
    lines: list[str] = []
    for index, row in enumerate(rows[:200]):
        cells = [cell.replace("|", "\\|").replace("\n", " ") for cell in row]
        lines.append("| " + " | ".join(cells) + " |")
        if index == 0:
            lines.append("| " + " | ".join("---" for _ in row) + " |")
    return "\n".join(lines)


def _load_url(url: str, log: LogFn | None = None) -> SourceDocument:
    try:
        response = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 PortablePPTStudio/0.1"})
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to fetch URL: {url} ({exc})")

    content_type = response.headers.get("content-type", "")
    if "pdf" in content_type.lower() or url.split("?", 1)[0].lower().endswith(".pdf"):
        temp_pdf = Path(tempfile.gettempdir()) / f"pptstudio_{uuid.uuid4().hex}.pdf"
        temp_pdf.write_bytes(response.content)
        try:
            return _load_pdf(temp_pdf, log)
        finally:
            temp_pdf.unlink(missing_ok=True)
    if "html" in content_type:
        text = strip_html(response.text)
        kind = "web"
    else:
        text = response.text
        kind = "web-text"
    if log:
        log(f"Fetched web page: {url}")
    return SourceDocument(title=url.rsplit("/", 1)[-1] or "web", text=truncate_text(text), kind=kind, path=url)


def load_source(item: str, log: LogFn | None = None) -> SourceDocument:
    item = item.strip()
    if item.startswith(("http://", "https://")):
        return _load_url(item, log)

    path = Path(item)
    if not path.exists():
        raise FileNotFoundError(f"Input does not exist: {item}")

    suffix = path.suffix.lower()
    if suffix in (".txt", ".md", ".markdown", ".csv", ".json"):
        return _load_text_file(path, log)
    if suffix in (".html", ".htm"):
        return _load_html_file(path, log)
    if suffix == ".pdf":
        return _load_pdf(path, log)
    if suffix == ".docx":
        return _load_docx(path, log)
    if suffix in (".xlsx", ".xlsm"):
        return _load_xlsx(path, log)
    if suffix in (".doc", ".xls", ".ppt", ".pptx"):
        raise UnsupportedFormatError(
            f"{suffix} files need Office/WPS conversion first in this version: {path.name}"
        )
    raise UnsupportedFormatError(f"Unsupported input type: {suffix or path.name}")


def load_sources(items: list[str], direct_text: str = "", log: LogFn | None = None) -> list[SourceDocument]:
    sources: list[SourceDocument] = []
    for item in items:
        sources.append(load_source(item, log))
    if direct_text.strip():
        sources.append(
            SourceDocument(
                title="Direct Text",
                text=truncate_text(direct_text),
                kind="direct-text",
                path="",
            )
        )
    return sources
