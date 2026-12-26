"""PDF to page-numbered text. No OCR: pages without a text layer are reported, not guessed."""

import io

from pypdf import PdfReader

from covergap.analysis.models.schemas import Document, Page
from covergap.analysis.services.ports import MAX_FILE_BYTES, DocumentError

MAX_PAGES = 300


def clean(text: str) -> str:
    """A damaged font can give half characters, which cannot be saved."""
    return text.encode("utf-8", "replace").decode()


def _pages(data: bytes, name: str) -> list[Page]:
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise DocumentError("pdf_encrypted", f"{name}: encrypted PDFs are not supported", name=name)
    if len(reader.pages) > MAX_PAGES:
        raise DocumentError(
            "pdf_too_long", f"{name}: more than {MAX_PAGES} pages", name=name, limit=MAX_PAGES
        )
    return [
        Page(number=i, text=clean(page.extract_text() or ""))
        for i, page in enumerate(reader.pages, 1)
    ]


def read_pdf(data: bytes, name: str, doc_id: str) -> Document:
    if len(data) > MAX_FILE_BYTES:
        limit = MAX_FILE_BYTES // 1024 // 1024
        raise DocumentError(
            "file_too_large", f"{name}: file is larger than {limit} MB", name=name, limit=limit
        )
    if not data.startswith(b"%PDF-"):
        raise DocumentError("not_a_pdf", f"{name}: not a PDF", name=name)
    try:
        pages = _pages(data, name)
    except DocumentError:
        raise
    except Exception as exc:  # pypdf raises many types on damaged files, not only its own
        raise DocumentError("pdf_unreadable", f"{name}: could not be read", name=name) from exc
    if not any(p.text.strip() for p in pages):
        raise DocumentError("pdf_no_text", f"{name}: no text layer (scanned document?)", name=name)
    return Document(id=doc_id, name=name, pages=pages)
