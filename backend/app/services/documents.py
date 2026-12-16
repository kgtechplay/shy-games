"""Turn admin-supplied material (pasted text and uploaded files) into plain text for the LLM."""

from __future__ import annotations

import io
from pathlib import PurePath

from fastapi import HTTPException, status

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_SOURCE_CHARS = 40_000  # per input (pasted text, or text extracted from the file)

TEXT_EXTENSIONS = {".txt", ".md", ".markdown", ".csv"}
SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | {".pdf", ".docx"}


def _bad_request(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1", errors="replace")


def _extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise _bad_request("That PDF is password protected. Remove the password and upload it again.")
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
    except HTTPException:
        raise
    except (PyPdfError, ValueError, KeyError, OSError) as exc:
        raise _bad_request("That PDF could not be read. Try another file or paste the text instead.") from exc
    return "\n\n".join(page for page in pages if page)


def _extract_docx(data: bytes) -> str:
    from docx import Document

    try:
        document = Document(io.BytesIO(data))
    except Exception as exc:  # python-docx raises several unrelated types for bad files
        raise _bad_request("That Word file could not be read. Try another file or paste the text instead.") from exc

    parts = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def extract_text_from_upload(filename: str, data: bytes) -> str:
    """Return the readable text of an uploaded file, or raise a 400 with a friendly reason."""
    extension = PurePath(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise _bad_request(
            f"Unsupported file type '{extension or 'unknown'}'. Upload a "
            + ", ".join(sorted(SUPPORTED_EXTENSIONS))
            + " file, or paste the text instead."
        )
    if not data:
        raise _bad_request("The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise _bad_request(f"The file is too large. The limit is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")

    if extension == ".pdf":
        text = _extract_pdf(data)
    elif extension == ".docx":
        text = _extract_docx(data)
    else:
        text = _decode_text(data)

    text = text.replace("\x00", "").strip()
    if not text:
        raise _bad_request(
            "No readable text was found in that file. Scanned PDFs and images are not supported - "
            "paste the text instead."
        )
    if len(text) > MAX_SOURCE_CHARS:
        raise _bad_request(
            f"The file has {len(text):,} characters of text; the limit is {MAX_SOURCE_CHARS:,} "
            "(roughly 15 pages). Upload a shorter extract."
        )
    return text


def build_source_material(
    *,
    pasted_text: str,
    file_name: str | None,
    file_text: str | None,
) -> tuple[str, str]:
    """Combine pasted text and file text. Returns (material_for_llm, human_label)."""
    pasted = pasted_text.strip()
    if len(pasted) > MAX_SOURCE_CHARS:
        raise _bad_request(
            f"The pasted text has {len(pasted):,} characters; the limit is {MAX_SOURCE_CHARS:,}. "
            "Paste a shorter passage."
        )

    sections: list[str] = []
    labels: list[str] = []
    if pasted:
        sections.append(f"[Pasted text]\n{pasted}")
        labels.append("Pasted text")
    if file_text:
        name = file_name or "attached file"
        sections.append(f"[Attached file: {name}]\n{file_text}")
        labels.append(name)

    return "\n\n".join(sections), " + ".join(labels)
