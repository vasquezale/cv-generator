"""PDF test helpers."""

from pathlib import Path

import fitz


def write_pdf(path: Path, text: str) -> Path:
    """Write a minimal text-based PDF for extraction tests."""
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    document.save(path)
    document.close()
    return path
