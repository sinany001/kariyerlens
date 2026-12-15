"""Text extraction from uploaded CV documents (PDF, DOCX, TXT)."""
import io

from docx import Document
from pypdf import PdfReader


class UnsupportedDocument(ValueError):
    pass


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(pages)
    elif name.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        text = "\n".join(parts)
    elif name.endswith(".txt") or name.endswith(".md"):
        text = data.decode("utf-8", errors="replace")
    else:
        raise UnsupportedDocument("Only PDF, DOCX and TXT files are supported.")

    text = text.replace("\x00", "").strip()
    if len(text) < 30:
        # Usually a scanned PDF with no text layer.
        raise UnsupportedDocument("No readable text found. Scanned PDFs are not supported; please upload a text-based PDF or DOCX.")
    return text
