"""Extract job-description source data from PDF files."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
from pathlib import Path

import fitz

from cv_generator.schemas import JDSource, JDSourceType


class JDIntakeError(ValueError):
    """Raised when a job-description source cannot be processed."""


@dataclass(frozen=True)
class ExtractedPDFText:
    """Text and diagnostics extracted from a PDF job description."""

    text: str
    page_count: int
    warnings: list[str]


def compute_file_sha256(path: Path) -> str:
    """Compute a stable SHA256 hash for an input file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_pdf_text(path: Path) -> ExtractedPDFText:
    """Extract plain text from every page in a PDF file."""
    _validate_pdf_path(path)
    warnings: list[str] = []

    try:
        document = fitz.open(path)
    except (fitz.FileDataError, RuntimeError) as exc:
        raise JDIntakeError(f"Invalid PDF file: {path}") from exc

    with document:
        page_texts = [
            _extract_page_text(document, page_number)
            for page_number in range(document.page_count)
        ]

    text = "\n\n".join(page_text for page_text in page_texts if page_text)
    if not text.strip():
        warnings.append("No extractable text was found. The PDF may be scanned or image-based.")

    return ExtractedPDFText(text=text, page_count=len(page_texts), warnings=warnings)


def build_jd_source(path: Path) -> JDSource:
    """Build a validated JDSource contract from a PDF path."""
    pdf_path = path.expanduser()
    extracted = extract_pdf_text(pdf_path)
    return JDSource(
        source_type=JDSourceType.PDF,
        source_path=str(pdf_path),
        original_filename=pdf_path.name,
        file_sha256=compute_file_sha256(pdf_path),
        extracted_text=extracted.text,
        page_count=extracted.page_count,
        extracted_at_utc=datetime.now(UTC).replace(microsecond=0).isoformat(),
        extraction_warnings=extracted.warnings,
    )


def _validate_pdf_path(path: Path) -> None:
    if not path.exists():
        raise JDIntakeError(f"JD PDF does not exist: {path}")
    if not path.is_file():
        raise JDIntakeError(f"JD PDF path is not a file: {path}")
    if path.suffix.lower() != ".pdf":
        raise JDIntakeError(f"JD source must be a PDF file: {path}")


def _extract_page_text(document: fitz.Document, page_number: int) -> str:
    page = document.load_page(page_number)
    return page.get_text("text").strip()
