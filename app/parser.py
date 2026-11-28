"""Extract plain text from uploaded CV files (PDF or text)."""

import io
import re

from pypdf import PdfReader
from pypdf.errors import PdfReadError

SUPPORTED_EXTENSIONS = (".pdf", ".txt", ".md")
MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB


def _clean(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text(filename: str, content: bytes) -> str:
    name = (filename or "").lower()
    if not name.endswith(SUPPORTED_EXTENSIONS):
        raise ValueError(f"Unsupported file type. Upload one of: {', '.join(SUPPORTED_EXTENSIONS)}")
    if len(content) > MAX_FILE_BYTES:
        raise ValueError("File is larger than 5 MB.")

    if name.endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(content))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except PdfReadError as exc:
            raise ValueError(f"Could not read the PDF: {exc}") from exc
    else:
        text = content.decode("utf-8", errors="replace")

    text = _clean(text)
    if len(text) < 50:
        raise ValueError("Could not extract enough text. Is the PDF a scanned image?")
    return text
