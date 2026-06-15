"""High-level build orchestration for profile packs."""

from __future__ import annotations

from pathlib import Path

import yaml

from cv_generator.contact_links import expected_candidate_links
from cv_generator.draft_bullet_validator import validate_draft_bullets
from cv_generator.draft_cv_assembler import assemble_draft_cv
from cv_generator.draft_cv_validator import validate_draft_cv
from cv_generator.latex_renderer import render_latex_cv
from cv_generator.latex_validator import validate_latex_document
from cv_generator.loaders import (
    load_bullet_policy,
    load_cv_plan,
    load_draft_bullets,
    load_jd_analysis,
    load_profile_data,
)
from cv_generator.package_validator import PackageValidationOptions, validate_application_package
from cv_generator.pdf_compiler import compile_latex_pdf
from cv_generator.profile_pack_paths import ProfilePackPaths
from cv_generator.schemas import (
    DraftCV,
    ReportStatus,
    ValidationReport,
)
from cv_generator.validators import validate_cv_plan, validate_jd_analysis, validate_profile


class PackageBuildError(ValueError):
    """Raised when a profile pack is not ready for full CV delivery."""


def build_profile_pack(
    package_dir: Path,
    *,
    bullet_policy_path: Path | None = None,
    template_path: Path = Path("templates/latex/harvard_cv.tex"),
    xelatex_path: str = "xelatex",
) -> ValidationReport:
    """Build draft_cv.yaml, cv.tex, cv.pdf, and validation_report.yaml for a package."""
    paths = ProfilePackPaths(package_dir)
    bullet_policy = load_bullet_policy(bullet_policy_path) if bullet_policy_path else None

    profile = load_profile_data(paths.profile)
    jd_analysis = load_jd_analysis(paths.jd_analysis)
    plan = load_cv_plan(paths.cv_plan)
    draft_bullets = load_draft_bullets(paths.draft_bullets)

    _require_pass(validate_profile(profile), "ProfileData")
    _require_pass(validate_jd_analysis(jd_analysis), "JDAnalysis")
    _require_pass(validate_cv_plan(plan, profile, bullet_policy), "CVPlan")
    _require_pass(
        validate_draft_bullets(profile, plan, draft_bullets, bullet_policy),
        "DraftBulletSet",
    )

    draft_cv = assemble_draft_cv(profile, plan, draft_bullets, bullet_policy)
    _write_model(paths.draft_cv, draft_cv)
    _require_pass(validate_draft_cv(profile, plan, draft_cv, draft_bullets), "DraftCV")

    tex_content = render_latex_cv(draft_cv, template_path.read_text(encoding="utf-8"))
    paths.tex.write_text(tex_content, encoding="utf-8")
    _require_pass(validate_latex_document(tex_content, draft_cv), "LaTeX")

    compile_report = compile_latex_pdf(
        tex_path=paths.tex,
        output_dir=package_dir,
        xelatex_path=xelatex_path,
        max_pages=profile.preferences.max_pages,
        expected_links=expected_candidate_links(draft_cv),
    )
    _require_pass(compile_report, "PDF compilation")

    report = validate_application_package(
        package_dir=package_dir,
        options=PackageValidationOptions(
            bullet_policy_path=bullet_policy_path,
            tex_path=paths.tex,
            pdf_path=paths.pdf,
            compile_pdf=False,
            xelatex_path=xelatex_path,
        ),
    )
    _write_model(paths.validation_report, report)
    return report


def _require_pass(report: ValidationReport, label: str) -> None:
    if report.status == ReportStatus.PASS:
        return
    reasons = "; ".join(report.reasons) or "no detailed reasons provided"
    raise PackageBuildError(f"{label} must pass before build-pack can continue: {reasons}")


def _write_model(path: Path, model: DraftCV | ValidationReport) -> None:
    path.write_text(
        yaml.safe_dump(model.model_dump(mode="json"), sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
