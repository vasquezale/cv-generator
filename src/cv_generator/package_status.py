"""Stage-aware checks for editable profile packs."""

from __future__ import annotations

from pathlib import Path

from pydantic import ValidationError

from cv_generator.contact_links import expected_candidate_links
from cv_generator.draft_bullet_validator import validate_draft_bullets
from cv_generator.draft_cv_validator import validate_draft_cv
from cv_generator.latex_validator import validate_latex_document
from cv_generator.loaders import (
    LoaderError,
    load_bullet_policy,
    load_cv_plan,
    load_draft_cv,
    load_draft_bullets,
    load_jd_analysis,
    load_profile_data,
)
from cv_generator.pdf_validator import validate_pdf_document
from cv_generator.profile_pack_paths import ProfilePackPaths
from cv_generator.schemas import CheckStatus, ValidationCheck, ValidationReport
from cv_generator.validation_reports import report_from_checks
from cv_generator.validators import validate_cv_plan, validate_jd_analysis, validate_profile


def check_profile_pack(
    package_dir: Path,
    bullet_policy_path: Path | None = None,
) -> ValidationReport:
    """Check profile-pack progress without requiring every later artifact to exist yet."""
    checks: list[ValidationCheck] = []
    paths = ProfilePackPaths(package_dir)
    bullet_policy = _load_optional_bullet_policy(bullet_policy_path, checks)

    profile = _load_stage(paths.profile, "profile", checks, required=True, loader=load_profile_data)
    jd_analysis = _load_stage(
        paths.jd_analysis,
        "jd_analysis",
        checks,
        required=True,
        loader=load_jd_analysis,
    )
    plan = _load_stage(paths.cv_plan, "cv_plan", checks, required=True, loader=load_cv_plan)
    draft_bullets = _load_stage(
        paths.draft_bullets,
        "draft_bullets",
        checks,
        required=False,
        loader=load_draft_bullets,
    )
    draft_cv = _load_stage(
        paths.draft_cv,
        "draft_cv",
        checks,
        required=False,
        loader=load_draft_cv,
    )

    if profile is not None:
        checks.extend(validate_profile(profile).hard_checks)
    if jd_analysis is not None:
        checks.extend(validate_jd_analysis(jd_analysis).hard_checks)
    if profile is not None and plan is not None:
        checks.extend(validate_cv_plan(plan, profile, bullet_policy).hard_checks)
    if profile is not None and plan is not None and draft_bullets is not None:
        checks.extend(
            validate_draft_bullets(profile, plan, draft_bullets, bullet_policy).hard_checks
        )
    if profile is not None and plan is not None and draft_cv is not None:
        checks.extend(validate_draft_cv(profile, plan, draft_cv, draft_bullets).hard_checks)

    checks.extend(_latex_stage_checks(paths.tex, draft_cv))
    checks.extend(_pdf_stage_checks(paths.pdf, draft_cv))
    return report_from_checks(checks)


def _load_stage(path: Path, label: str, checks: list[ValidationCheck], *, required: bool, loader):
    if not path.exists():
        checks.append(_file_missing_check(path, label, required))
        return None
    checks.append(_file_exists_check(path, label))
    try:
        return loader(path)
    except (LoaderError, ValidationError) as exc:
        checks.append(
            ValidationCheck(
                id=f"{label}_loads",
                status=CheckStatus.FAIL,
                message=f"{path.name} exists but does not match its contract: {exc}.",
                affected_section=label,
            )
        )
        return None


def _file_exists_check(path: Path, label: str) -> ValidationCheck:
    return ValidationCheck(
        id=f"{label}_file_exists",
        status=CheckStatus.PASS,
        message=f"{path.name} exists.",
        affected_section=label,
    )


def _file_missing_check(path: Path, label: str, required: bool) -> ValidationCheck:
    status = CheckStatus.FAIL if required else CheckStatus.WARNING
    expectation = "Required" if required else "Next-stage"
    return ValidationCheck(
        id=f"{label}_file_exists",
        status=status,
        message=f"{expectation} package file is missing: {path.name}.",
        affected_section=label,
    )


def _load_optional_bullet_policy(
    bullet_policy_path: Path | None,
    checks: list[ValidationCheck],
):
    if bullet_policy_path is None:
        return None
    try:
        return load_bullet_policy(bullet_policy_path)
    except (LoaderError, ValidationError) as exc:
        checks.append(
            ValidationCheck(
                id="bullet_policy_loads",
                status=CheckStatus.FAIL,
                message=f"Bullet policy does not match its contract: {exc}.",
                affected_section="bullet_policy",
            )
        )
        return None


def _latex_stage_checks(tex_path: Path, draft_cv) -> list[ValidationCheck]:
    if not tex_path.exists():
        return [
            ValidationCheck(
                id="latex_file_exists",
                status=CheckStatus.WARNING,
                message="Next-stage package file is missing: cv.tex.",
                affected_section="latex",
            )
        ]

    checks = [_file_exists_check(tex_path, "latex")]
    if draft_cv is not None:
        checks.extend(
            validate_latex_document(
                tex_path.read_text(encoding="utf-8"),
                draft_cv,
            ).hard_checks
        )
    return checks


def _pdf_stage_checks(pdf_path: Path, draft_cv) -> list[ValidationCheck]:
    if not pdf_path.exists():
        return [
            ValidationCheck(
                id="pdf_file_exists",
                status=CheckStatus.WARNING,
                message="Next-stage package file is missing: cv.pdf.",
                affected_section="pdf",
            )
        ]

    expected_links = expected_candidate_links(draft_cv) if draft_cv is not None else []
    return [
        _file_exists_check(pdf_path, "pdf"),
        *validate_pdf_document(pdf_path, expected_links=expected_links).hard_checks,
    ]
