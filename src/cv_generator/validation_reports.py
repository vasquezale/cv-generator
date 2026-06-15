"""Shared helpers for building validation reports."""

from __future__ import annotations

from cv_generator.schemas import CheckStatus, ReportStatus, ValidationCheck, ValidationReport


def report_from_checks(checks: list[ValidationCheck]) -> ValidationReport:
    """Build a validation report from hard and soft checks."""
    has_fail = any(check.status == CheckStatus.FAIL for check in checks)
    has_warning = any(check.status == CheckStatus.WARNING for check in checks)

    if has_fail:
        status = ReportStatus.BLOCKED
    elif has_warning:
        status = ReportStatus.NEEDS_HUMAN_REVIEW
    else:
        status = ReportStatus.PASS

    return ValidationReport(
        status=status,
        hard_checks=checks,
        human_review_required=status != ReportStatus.PASS,
        reasons=[
            check.message
            for check in checks
            if check.status in {CheckStatus.FAIL, CheckStatus.WARNING}
        ],
    )
