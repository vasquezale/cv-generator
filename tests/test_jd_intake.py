"""Tests for PDF job-description intake."""

import pytest

from cv_generator.jd_intake import (
    JDIntakeError,
    build_jd_source,
    compute_file_sha256,
    extract_pdf_text,
)
from cv_generator.schemas import JDSourceType
from tests.pdf_helpers import write_pdf


def test_compute_file_sha256_is_stable(tmp_path):
    path = tmp_path / "sample.pdf"
    path.write_bytes(b"same content")

    assert compute_file_sha256(path) == compute_file_sha256(path)


def test_extract_pdf_text_rejects_missing_file(tmp_path):
    missing_path = tmp_path / "missing.pdf"

    with pytest.raises(JDIntakeError, match="does not exist"):
        extract_pdf_text(missing_path)


def test_extract_pdf_text_rejects_non_pdf_file(tmp_path):
    text_path = tmp_path / "job.txt"
    text_path.write_text("Python internship", encoding="utf-8")

    with pytest.raises(JDIntakeError, match="PDF"):
        extract_pdf_text(text_path)


def test_build_jd_source_extracts_text_from_pdf(tmp_path):
    pdf_path = write_pdf(tmp_path / "job_description.pdf", "Machine Learning Intern\nOpenCV")

    source = build_jd_source(pdf_path)

    assert source.source_type == JDSourceType.PDF
    assert source.original_filename == "job_description.pdf"
    assert source.file_sha256 == compute_file_sha256(pdf_path)
    assert source.page_count == 1
    assert "Machine Learning Intern" in source.extracted_text
    assert "OpenCV" in source.extracted_text
    assert source.extraction_warnings == []
