"""Validation helpers for generated PDF CV artifacts."""

from __future__ import annotations

from pathlib import Path

import fitz

from cv_generator.schemas import CheckStatus, ValidationCheck, ValidationReport
from cv_generator.validation_reports import report_from_checks


def validate_pdf_document(
    pdf_path: Path,
    max_pages: int = 2,
    expected_links: list[str] | None = None,
) -> ValidationReport:
    """Validate a generated PDF for basic delivery readiness."""
    checks: list[ValidationCheck] = []
    checks.extend(_open_pdf_checks(pdf_path, max_pages))

    if not _pdf_can_be_opened(pdf_path):
        return report_from_checks(checks)

    checks.append(_pdf_text_check(pdf_path))
    checks.extend(_pdf_link_checks(pdf_path, expected_links or []))
    return report_from_checks(checks)


def _open_pdf_checks(pdf_path: Path, max_pages: int) -> list[ValidationCheck]:
    if not pdf_path.exists():
        return [
            ValidationCheck(
                id="pdf_exists",
                status=CheckStatus.FAIL,
                message=f"PDF file does not exist: {pdf_path}.",
                affected_section="pdf",
            )
        ]

    try:
        with fitz.open(pdf_path) as document:
            page_count = document.page_count
    except fitz.FileDataError as exc:
        return [
            ValidationCheck(
                id="pdf_readable",
                status=CheckStatus.FAIL,
                message=f"PDF file cannot be opened: {exc}.",
                affected_section="pdf",
            )
        ]

    checks = [
        ValidationCheck(
            id="pdf_exists",
            status=CheckStatus.PASS,
            message=f"PDF file exists: {pdf_path}.",
            affected_section="pdf",
        ),
        ValidationCheck(
            id="pdf_readable",
            status=CheckStatus.PASS,
            message="PDF file can be opened.",
            affected_section="pdf",
        ),
    ]

    if page_count < 1:
        checks.append(
            ValidationCheck(
                id="pdf_has_pages",
                status=CheckStatus.FAIL,
                message="PDF has no pages.",
                affected_section="pdf",
            )
        )
    else:
        checks.append(
            ValidationCheck(
                id="pdf_has_pages",
                status=CheckStatus.PASS,
                message=f"PDF has {page_count} page(s).",
                affected_section="pdf",
            )
        )

    if page_count > max_pages:
        checks.append(
            ValidationCheck(
                id="pdf_page_count_within_limit",
                status=CheckStatus.FAIL,
                message=f"PDF has {page_count} pages, exceeding max_pages={max_pages}.",
                affected_section="pdf",
            )
        )
    else:
        checks.append(
            ValidationCheck(
                id="pdf_page_count_within_limit",
                status=CheckStatus.PASS,
                message=f"PDF page count is within max_pages={max_pages}.",
                affected_section="pdf",
            )
        )
    return checks


def _pdf_text_check(pdf_path: Path) -> ValidationCheck:
    with fitz.open(pdf_path) as document:
        text = "\n".join(page.get_text("text").strip() for page in document)

    if not text.strip():
        return ValidationCheck(
            id="pdf_extractable_text_present",
            status=CheckStatus.FAIL,
            message="PDF has no extractable text.",
            affected_section="pdf",
        )
    return ValidationCheck(
        id="pdf_extractable_text_present",
        status=CheckStatus.PASS,
        message="PDF has extractable text.",
        affected_section="pdf",
    )


def _pdf_link_checks(pdf_path: Path, expected_links: list[str]) -> list[ValidationCheck]:
    if not expected_links:
        return []

    with fitz.open(pdf_path) as document:
        actual_links = {
            link["uri"]
            for page in document
            for link in page.get_links()
            if link.get("uri")
        }

    checks: list[ValidationCheck] = []
    for expected_link in expected_links:
        if expected_link in actual_links:
            checks.append(
                ValidationCheck(
                    id="pdf_contains_expected_link",
                    status=CheckStatus.PASS,
                    message=f"PDF contains expected link: {expected_link}.",
                    affected_section="pdf",
                )
            )
        else:
            checks.append(
                ValidationCheck(
                    id="pdf_contains_expected_link",
                    status=CheckStatus.FAIL,
                    message=f"PDF is missing expected link: {expected_link}.",
                    affected_section="pdf",
                )
            )
    return checks


def _pdf_can_be_opened(pdf_path: Path) -> bool:
    if not pdf_path.exists():
        return False
    try:
        with fitz.open(pdf_path):
            return True
    except fitz.FileDataError:
        return False
