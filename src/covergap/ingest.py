"""PDF to page-numbered text. No OCR: pages without a text layer are reported, not guessed."""

import io

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from .schemas import Document, Page

MAX_BYTES = 25 * 1024 * 1024
MAX_PAGES = 300


class IngestError(ValueError):
    pass


def read_pdf(data: bytes, name: str, doc_id: str) -> Document:
    if len(data) > MAX_BYTES:
        raise IngestError(f"{name}: file is larger than {MAX_BYTES // 1024 // 1024} MB")
    if not data.startswith(b"%PDF-"):
        raise IngestError(f"{name}: not a PDF")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise IngestError(f"{name}: encrypted PDFs are not supported")
        if len(reader.pages) > MAX_PAGES:
            raise IngestError(f"{name}: more than {MAX_PAGES} pages")
        pages = [
            Page(number=i, text=page.extract_text() or "")
            for i, page in enumerate(reader.pages, start=1)
        ]
    except PyPdfError as exc:
        raise IngestError(f"{name}: could not be read") from exc
    if not any(p.text.strip() for p in pages):
        raise IngestError(f"{name}: no text layer (scanned document?)")
    return Document(id=doc_id, name=name, pages=pages)
