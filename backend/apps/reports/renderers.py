"""HTML-to-PDF rendering.

Rendering is abstracted so production can use headless Chromium (best CSS fidelity)
while dev/tests use a lightweight stub that emits a valid minimal PDF without any
browser dependency. PDF generation runs on a dedicated Celery queue because
Chromium is CPU/memory intensive.
"""
from __future__ import annotations

import abc

from django.conf import settings
from django.utils.module_loading import import_string


class PDFRenderer(abc.ABC):
    @abc.abstractmethod
    def render(self, *, html: str) -> bytes:
        ...


class StubPDFRenderer(PDFRenderer):
    """Render the report's text into a real, readable PDF — no browser needed.

    Not a faithful HTML render (production uses headless Chromium for that), but it
    strips the HTML to text and draws it on paginated A4 pages with a proper xref
    table, so the downloaded PDF actually shows the report content in any viewer.
    """

    def render(self, *, html: str) -> bytes:
        return _build_text_pdf(_html_to_lines(html))


def _html_to_lines(html: str) -> list[str]:
    """Strip HTML to wrapped plain-text lines, preserving block breaks."""
    import html as _htmlmod
    import re

    s = re.sub(r"(?is)<\s*(script|style)[^>]*>.*?<\s*/\s*\1\s*>", " ", html)
    s = re.sub(r"(?i)<\s*li[^>]*>", "\n  • ", s)
    s = re.sub(r"(?i)<\s*(br|/p|/h[1-6]|/li|/tr|/div|/table)\s*/?>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = _htmlmod.unescape(s)

    lines: list[str] = []
    for raw in s.split("\n"):
        raw = re.sub(r"[ \t]+", " ", raw).strip()
        if not raw:
            continue
        while len(raw) > 95:
            cut = raw.rfind(" ", 0, 95)
            cut = cut if cut > 0 else 95
            lines.append(raw[:cut])
            raw = raw[cut:].strip()
        lines.append(raw)
    return lines or ["Inspection report"]


def _build_text_pdf(lines: list[str]) -> bytes:
    """Assemble a valid multi-page PDF drawing the given text lines."""
    def esc(t: str) -> str:
        return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    per_page = 52
    pages = [lines[i:i + per_page] for i in range(0, len(lines), per_page)] or [["Inspection report"]]
    n = len(pages)

    parts: dict[int, bytes] = {}
    kids = [5 + 2 * i for i in range(n)]
    parts[1] = b"<</Type/Catalog/Pages 2 0 R>>"
    parts[2] = ("<</Type/Pages/Kids[" + " ".join(f"{k} 0 R" for k in kids) + f"]/Count {n}>>").encode()
    parts[3] = b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"
    for i, page_lines in enumerate(pages):
        content_id, page_id = 4 + 2 * i, 5 + 2 * i
        stream = "BT /F1 11 Tf 13 TL 50 760 Td\n"
        for ln in page_lines:
            stream += f"({esc(ln)}) Tj T*\n"
        stream += "ET"
        sb = stream.encode("latin-1", "replace")
        parts[content_id] = f"<</Length {len(sb)}>>\nstream\n".encode() + sb + b"\nendstream"
        parts[page_id] = (
            "<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]"
            f"/Resources<</Font<</F1 3 0 R>>>>/Contents {content_id} 0 R>>"
        ).encode()

    max_id = 3 + 2 * n
    out = b"%PDF-1.4\n"
    offsets: dict[int, int] = {}
    for oid in range(1, max_id + 1):
        offsets[oid] = len(out)
        out += f"{oid} 0 obj\n".encode() + parts[oid] + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {max_id + 1}\n".encode() + b"0000000000 65535 f \n"
    for oid in range(1, max_id + 1):
        out += f"{offsets[oid]:010d} 00000 n \n".encode()
    out += f"trailer<</Size {max_id + 1}/Root 1 0 R>>\nstartxref\n{xref_pos}\n%%EOF".encode()
    return out


class PlaywrightPDFRenderer(PDFRenderer):
    def render(self, *, html: str) -> bytes:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox"])
            try:
                page = browser.new_page()
                page.set_content(html, wait_until="networkidle")
                return page.pdf(format="A4", print_background=True)
            finally:
                browser.close()


def get_pdf_renderer() -> PDFRenderer:
    return import_string(settings.PDF_RENDERER)()
