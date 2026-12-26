"""PDF to page-numbered text. No OCR: pages without a text layer are reported, not guessed."""

import io

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from ..models.schemas import Document, Page
from ..services.ports import MAX_FILE_BYTES, DocumentError

MAX_PAGES = 300


def read_pdf(data: bytes, name: str, doc_id: str) -> Document:
    if len(data) > MAX_FILE_BYTES:
        raise DocumentError(f"{name}: file is larger than {MAX_FILE_BYTES // 1024 // 1024} MB")
    if not data.startswith(b"%PDF-"):
        raise DocumentError(f"{name}: not a PDF")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise DocumentError(f"{name}: encrypted PDFs are not supported")
        if len(reader.pages) > MAX_PAGES:
            raise DocumentError(f"{name}: more than {MAX_PAGES} pages")
        pages = [
            Page(number=i, text=page.extract_text() or "")
            for i, page in enumerate(reader.pages, start=1)
        ]
    except PyPdfError as exc:
        raise DocumentError(f"{name}: could not be read") from exc
    if not any(p.text.strip() for p in pages):
        raise DocumentError(f"{name}: no text layer (scanned document?)")
    return Document(id=doc_id, name=name, pages=pages)
