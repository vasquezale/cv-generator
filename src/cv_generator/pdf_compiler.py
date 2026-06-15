"""Compile LaTeX CV documents into PDF and validate the output."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from cv_generator.pdf_validator import validate_pdf_document
from cv_generator.schemas import CheckStatus, ValidationCheck, ValidationReport
from cv_generator.validation_reports import report_from_checks


def compile_latex_pdf(
    tex_path: Path,
    output_dir: Path | None = None,
    xelatex_path: str = "xelatex",
    max_pages: int = 2,
    expected_links: list[str] | None = None,
) -> ValidationReport:
    """Compile a LaTeX document with XeLaTeX and validate the generated PDF."""
    output_directory = output_dir or tex_path.parent
    pdf_path = output_directory / tex_path.with_suffix(".pdf").name
    checks: list[ValidationCheck] = []

    if not tex_path.exists():
        checks.append(
            ValidationCheck(
                id="latex_source_exists",
                status=CheckStatus.FAIL,
                message=f"LaTeX source does not exist: {tex_path}.",
                affected_section="latex",
            )
        )
        return report_from_checks(checks)

    output_directory.mkdir(parents=True, exist_ok=True)
    checks.append(_run_xelatex(tex_path, output_directory, xelatex_path))
    if checks[-1].status == CheckStatus.FAIL:
        return report_from_checks(checks)

    pdf_report = validate_pdf_document(
        pdf_path=pdf_path,
        max_pages=max_pages,
        expected_links=expected_links or [],
    )
    checks.extend(pdf_report.hard_checks)
    return report_from_checks(checks)


def _run_xelatex(tex_path: Path, output_dir: Path, xelatex_path: str) -> ValidationCheck:
    command = [
        *_compiler_executable(xelatex_path),
        "-interaction=nonstopmode",
        "-halt-on-error",
        "-output-directory",
        str(output_dir),
        str(tex_path),
    ]
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except OSError as exc:
        return ValidationCheck(
            id="pdf_compilation_succeeded",
            status=CheckStatus.FAIL,
            message=f"XeLaTeX could not be started: {exc}.",
            affected_section="pdf",
        )
    except subprocess.TimeoutExpired:
        return ValidationCheck(
            id="pdf_compilation_succeeded",
            status=CheckStatus.FAIL,
            message="XeLaTeX timed out after 60 seconds.",
            affected_section="pdf",
        )

    if completed.returncode != 0:
        detail = _last_nonempty_line(completed.stderr) or _last_nonempty_line(completed.stdout)
        return ValidationCheck(
            id="pdf_compilation_succeeded",
            status=CheckStatus.FAIL,
            message=f"XeLaTeX failed with exit code {completed.returncode}: {detail}",
            affected_section="pdf",
        )

    return ValidationCheck(
        id="pdf_compilation_succeeded",
        status=CheckStatus.PASS,
        message="XeLaTeX completed successfully.",
        affected_section="pdf",
    )


def _last_nonempty_line(value: str) -> str:
    lines = [line.strip() for line in value.splitlines() if line.strip()]
    return lines[-1] if lines else ""


def _compiler_executable(xelatex_path: str) -> list[str]:
    if xelatex_path.endswith(".py"):
        return [sys.executable, xelatex_path]
    return [xelatex_path]
