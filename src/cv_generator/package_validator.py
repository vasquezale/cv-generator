"""Application-package validation for complete CV delivery folders."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from cv_generator.contact_links import expected_candidate_links
from cv_generator.draft_bullet_validator import validate_draft_bullets
from cv_generator.draft_cv_validator import validate_draft_cv
from cv_generator.latex_validator import validate_latex_document
from cv_generator.loaders import (
    load_bullet_policy,
    load_cv_plan,
    load_draft_cv,
    load_draft_bullets,
    load_jd_analysis,
    load_profile_data,
)
from cv_generator.pdf_compiler import compile_latex_pdf
from cv_generator.pdf_validator import validate_pdf_document
from cv_generator.schemas import CheckStatus, DraftCV, ValidationCheck
from cv_generator.schemas import ValidationReport
from cv_generator.validation_reports import report_from_checks
from cv_generator.validators import validate_cv_plan, validate_jd_analysis, validate_profile


class PackageValidationError(ValueError):
    """Raised when a package folder cannot be interpreted safely."""


def validate_application_package(
    package_dir: Path,
    options: PackageValidationOptions | None = None,
) -> ValidationReport:
    """Validate a complete application package folder."""
    validation_options = options or PackageValidationOptions()
    paths = _resolve_package_paths(
        package_dir,
        validation_options.tex_path,
        validation_options.pdf_path,
    )
    checks = _required_file_checks(paths.required_files)
    if any(check.status == CheckStatus.FAIL for check in checks):
        return report_from_checks(checks)

    profile = load_profile_data(paths.profile_path)
    jd_analysis = load_jd_analysis(paths.jd_analysis_path)
    plan = load_cv_plan(paths.cv_plan_path)
    draft_bullets = load_draft_bullets(paths.draft_bullets_path)
    draft_cv = load_draft_cv(paths.draft_cv_path)
    bullet_policy = (
        load_bullet_policy(validation_options.bullet_policy_path)
        if validation_options.bullet_policy_path
        else None
    )

    checks.extend(validate_profile(profile).hard_checks)
    checks.extend(validate_jd_analysis(jd_analysis).hard_checks)
    checks.extend(validate_cv_plan(plan, profile, bullet_policy).hard_checks)
    checks.extend(validate_draft_bullets(profile, plan, draft_bullets, bullet_policy).hard_checks)
    checks.extend(validate_draft_cv(profile, plan, draft_cv, draft_bullets).hard_checks)
    checks.extend(_latex_checks(paths.tex_path, draft_cv))
    checks.extend(_pdf_checks(paths, profile.preferences.max_pages, draft_cv, validation_options))
    return report_from_checks(checks)


@dataclass(frozen=True)
class PackageValidationOptions:
    """Options that alter application-package validation behavior."""

    bullet_policy_path: Path | None = None
    tex_path: Path | None = None
    pdf_path: Path | None = None
    compile_pdf: bool = False
    xelatex_path: str = "xelatex"


@dataclass(frozen=True)
class _PackagePaths:
    profile_path: Path
    jd_analysis_path: Path
    cv_plan_path: Path
    draft_bullets_path: Path
    draft_cv_path: Path
    tex_path: Path
    pdf_path: Path

    @property
    def required_files(self) -> list[Path]:
        return [
            self.profile_path,
            self.jd_analysis_path,
            self.cv_plan_path,
            self.draft_bullets_path,
            self.draft_cv_path,
            self.tex_path,
        ]


def _resolve_package_paths(
    package_dir: Path,
    tex_path: Path | None,
    pdf_path: Path | None,
) -> _PackagePaths:
    if not package_dir.exists():
        raise PackageValidationError(f"Package directory does not exist: {package_dir}.")
    if not package_dir.is_dir():
        raise PackageValidationError(f"Package path is not a directory: {package_dir}.")

    resolved_tex_path = tex_path or _find_single_file(package_dir, "*.tex", "LaTeX")
    resolved_pdf_path = pdf_path or resolved_tex_path.with_suffix(".pdf")
    return _PackagePaths(
        profile_path=package_dir / "profile.yaml",
        jd_analysis_path=package_dir / "jd_analysis.yaml",
        cv_plan_path=package_dir / "cv_plan.yaml",
        draft_bullets_path=package_dir / "draft_bullets.yaml",
        draft_cv_path=package_dir / "draft_cv.yaml",
        tex_path=resolved_tex_path,
        pdf_path=resolved_pdf_path,
    )


def _find_single_file(package_dir: Path, pattern: str, label: str) -> Path:
    matches = sorted(package_dir.glob(pattern))
    if not matches:
        raise PackageValidationError(
            f"Package directory {package_dir} does not contain a {label} file matching {pattern}."
        )
    if len(matches) > 1:
        names = ", ".join(path.name for path in matches)
        raise PackageValidationError(
            f"Package directory {package_dir} has multiple {label} files: {names}. "
            "Pass --tex-path explicitly."
        )
    return matches[0]


def _required_file_checks(paths: list[Path]) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    for path in paths:
        if path.exists():
            checks.append(
                ValidationCheck(
                    id="package_required_file_exists",
                    status=CheckStatus.PASS,
                    message=f"Required package file exists: {path.name}.",
                    affected_section="package",
                )
            )
        else:
            checks.append(
                ValidationCheck(
                    id="package_required_file_exists",
                    status=CheckStatus.FAIL,
                    message=f"Required package file is missing: {path}.",
                    affected_section="package",
                )
            )
    return checks


def _latex_checks(tex_path: Path, draft_cv: DraftCV) -> list[ValidationCheck]:
    tex_content = tex_path.read_text(encoding="utf-8")
    return validate_latex_document(tex_content, draft_cv).hard_checks


def _pdf_checks(
    paths: _PackagePaths,
    max_pages: int,
    draft_cv: DraftCV,
    options: PackageValidationOptions,
) -> list[ValidationCheck]:
    expected_links = expected_candidate_links(draft_cv)
    if options.compile_pdf:
        report = compile_latex_pdf(
            tex_path=paths.tex_path,
            output_dir=paths.tex_path.parent,
            xelatex_path=options.xelatex_path,
            max_pages=max_pages,
            expected_links=expected_links,
        )
        return report.hard_checks
    report = validate_pdf_document(
        pdf_path=paths.pdf_path,
        max_pages=max_pages,
        expected_links=expected_links,
    )
    return report.hard_checks
