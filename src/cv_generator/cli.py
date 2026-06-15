"""Command-line interface for validating CV Generator data files."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import yaml
from pydantic import ValidationError

from cv_generator.bullet_task_exporter import export_bullet_task
from cv_generator.contact_links import expected_candidate_links
from cv_generator.cv_planner import propose_cv_plan
from cv_generator.draft_bullet_validator import validate_draft_bullets
from cv_generator.draft_cv_assembler import DraftCVAssemblyError, assemble_draft_cv
from cv_generator.draft_cv_validator import validate_draft_cv
from cv_generator.jd_intake import JDIntakeError, build_jd_source
from cv_generator.latex_renderer import LatexRenderError, render_latex_cv
from cv_generator.latex_validator import validate_latex_document
from cv_generator.loaders import (
    LoaderError,
    load_alignment_aliases,
    load_bullet_policy,
    load_cv_plan,
    load_draft_cv,
    load_draft_bullets,
    load_jd_analysis,
    load_profile_data,
)
from cv_generator.package_validator import (
    PackageValidationError,
    PackageValidationOptions,
    validate_application_package,
)
from cv_generator.package_builder import PackageBuildError, build_profile_pack
from cv_generator.package_initializer import (
    PackageInitializationError,
    initialize_profile_pack,
)
from cv_generator.package_status import check_profile_pack
from cv_generator.pdf_compiler import compile_latex_pdf
from cv_generator.plan_approval import (
    PlanApprovalError,
    approve_plan_file,
    summarize_plan_for_review,
)
from cv_generator.schemas import BulletPolicy, ValidationReport
from cv_generator.validators import (
    validate_cv_plan,
    validate_jd_analysis,
    validate_profile,
)


class HumanApprovalError(ValueError):
    """Raised when a workflow step requires explicit human approval."""


def main(argv: Sequence[str] | None = None) -> int:
    """Run the cvgen command-line interface."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        report = args.handler(args)
    except (
        DraftCVAssemblyError,
        FileNotFoundError,
        HumanApprovalError,
        JDIntakeError,
        LatexRenderError,
        LoaderError,
        PackageBuildError,
        PackageInitializationError,
        PackageValidationError,
        PlanApprovalError,
        ValidationError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if report is None:
        return 0

    _print_report(report)
    return 0 if report.status == "pass" else 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cvgen",
        description="Validate CV Generator profile packs and CV plans.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    _add_validation_parsers(subparsers)
    _add_intake_and_planning_parsers(subparsers)
    _add_export_and_assembly_parsers(subparsers)
    _add_delivery_parsers(subparsers)
    _add_agent_workflow_parsers(subparsers)

    return parser


def _add_validation_parsers(subparsers: argparse._SubParsersAction) -> None:
    profile_parser = subparsers.add_parser("validate-profile", help="Validate ProfileData YAML.")
    profile_parser.add_argument("profile_path", type=Path)
    profile_parser.set_defaults(handler=_handle_validate_profile)

    plan_parser = subparsers.add_parser("validate-plan", help="Validate CVPlan YAML.")
    plan_parser.add_argument("profile_path", type=Path)
    plan_parser.add_argument("plan_path", type=Path)
    plan_parser.add_argument("--bullet-policy", type=Path)
    plan_parser.set_defaults(handler=_handle_validate_plan)

    jd_analysis_parser = subparsers.add_parser(
        "validate-jd-analysis",
        help="Validate JDAnalysis YAML before CV planning.",
    )
    jd_analysis_parser.add_argument("analysis_path", type=Path)
    jd_analysis_parser.set_defaults(handler=_handle_validate_jd_analysis)

    draft_bullets_parser = subparsers.add_parser(
        "validate-draft-bullets",
        help="Validate drafted bullets against ProfileData and CVPlan YAML.",
    )
    draft_bullets_parser.add_argument("profile_path", type=Path)
    draft_bullets_parser.add_argument("plan_path", type=Path)
    draft_bullets_parser.add_argument("draft_bullets_path", type=Path)
    draft_bullets_parser.add_argument("--bullet-policy", type=Path)
    draft_bullets_parser.set_defaults(handler=_handle_validate_draft_bullets)

    draft_cv_parser = subparsers.add_parser(
        "validate-draft-cv",
        help="Validate assembled DraftCV YAML against ProfileData and CVPlan.",
    )
    draft_cv_parser.add_argument("profile_path", type=Path)
    draft_cv_parser.add_argument("plan_path", type=Path)
    draft_cv_parser.add_argument("draft_cv_path", type=Path)
    draft_cv_parser.add_argument("--draft-bullets", type=Path)
    draft_cv_parser.set_defaults(handler=_handle_validate_draft_cv)

    latex_parser = subparsers.add_parser(
        "validate-latex",
        help="Validate generated LaTeX before PDF compilation.",
    )
    latex_parser.add_argument("tex_path", type=Path)
    latex_parser.add_argument("--draft-cv", type=Path)
    latex_parser.set_defaults(handler=_handle_validate_latex)


def _add_intake_and_planning_parsers(subparsers: argparse._SubParsersAction) -> None:
    extract_jd_parser = subparsers.add_parser(
        "extract-jd",
        help="Extract a PDF job description into a JDSource YAML contract.",
    )
    extract_jd_parser.add_argument("pdf_path", type=Path)
    extract_jd_parser.add_argument("--output", "-o", type=Path)
    extract_jd_parser.set_defaults(handler=_handle_extract_jd)

    propose_plan_parser = subparsers.add_parser(
        "propose-plan",
        help="Propose a deterministic CVPlan from ProfileData and JDAnalysis YAML.",
    )
    propose_plan_parser.add_argument("profile_path", type=Path)
    propose_plan_parser.add_argument("analysis_path", type=Path)
    propose_plan_parser.add_argument("--aliases", type=Path)
    propose_plan_parser.add_argument("--output", "-o", type=Path)
    propose_plan_parser.set_defaults(handler=_handle_propose_plan)


def _add_export_and_assembly_parsers(subparsers: argparse._SubParsersAction) -> None:
    export_bullet_task_parser = subparsers.add_parser(
        "export-bullet-task",
        help="Export a Markdown bullet-writing task for an external agent.",
    )
    export_bullet_task_parser.add_argument("profile_path", type=Path)
    export_bullet_task_parser.add_argument("analysis_path", type=Path)
    export_bullet_task_parser.add_argument("plan_path", type=Path)
    export_bullet_task_parser.add_argument("--bullet-policy", type=Path)
    export_bullet_task_parser.add_argument(
        "--allow-unapproved",
        action="store_true",
        help="Export even when the CVPlan requires human review.",
    )
    export_bullet_task_parser.add_argument("--output", "-o", type=Path)
    export_bullet_task_parser.set_defaults(handler=_handle_export_bullet_task)

    assemble_draft_cv_parser = subparsers.add_parser(
        "assemble-draft-cv",
        help="Assemble renderer-ready DraftCV YAML from validated inputs.",
    )
    assemble_draft_cv_parser.add_argument("profile_path", type=Path)
    assemble_draft_cv_parser.add_argument("plan_path", type=Path)
    assemble_draft_cv_parser.add_argument("draft_bullets_path", type=Path)
    assemble_draft_cv_parser.add_argument("--bullet-policy", type=Path)
    assemble_draft_cv_parser.add_argument("--output", "-o", type=Path)
    assemble_draft_cv_parser.set_defaults(handler=_handle_assemble_draft_cv)

    render_latex_parser = subparsers.add_parser(
        "render-latex",
        help="Render Harvard-style LaTeX from validated DraftCV YAML.",
    )
    render_latex_parser.add_argument("draft_cv_path", type=Path)
    render_latex_parser.add_argument(
        "--template",
        type=Path,
        default=Path("templates/latex/harvard_cv.tex"),
    )
    render_latex_parser.add_argument("--output", "-o", type=Path)
    render_latex_parser.set_defaults(handler=_handle_render_latex)


def _add_delivery_parsers(subparsers: argparse._SubParsersAction) -> None:
    compile_pdf_parser = subparsers.add_parser(
        "compile-pdf",
        help="Compile a validated LaTeX CV into PDF and run basic PDF checks.",
    )
    compile_pdf_parser.add_argument("tex_path", type=Path)
    compile_pdf_parser.add_argument("--draft-cv", type=Path)
    compile_pdf_parser.add_argument("--output-dir", type=Path)
    compile_pdf_parser.add_argument("--xelatex", default="xelatex")
    compile_pdf_parser.add_argument("--max-pages", type=int, default=2)
    compile_pdf_parser.add_argument("--report-output", type=Path)
    compile_pdf_parser.set_defaults(handler=_handle_compile_pdf)

    validate_package_parser = subparsers.add_parser(
        "validate-package",
        help="Validate a complete application package folder.",
    )
    validate_package_parser.add_argument("package_dir", type=Path)
    validate_package_parser.add_argument("--bullet-policy", type=Path)
    validate_package_parser.add_argument("--tex-path", type=Path)
    validate_package_parser.add_argument("--pdf-path", type=Path)
    validate_package_parser.add_argument("--compile-pdf", action="store_true")
    validate_package_parser.add_argument("--xelatex", default="xelatex")
    validate_package_parser.add_argument("--output", "-o", type=Path)
    validate_package_parser.set_defaults(handler=_handle_validate_package)


def _add_agent_workflow_parsers(subparsers: argparse._SubParsersAction) -> None:
    init_pack_parser = subparsers.add_parser(
        "init-pack",
        help="Create a private editable profile pack from the public template.",
    )
    init_pack_parser.add_argument("package_name")
    init_pack_parser.add_argument("--destination-root", type=Path, default=Path("data/private"))
    init_pack_parser.add_argument(
        "--template",
        type=Path,
        default=Path("templates/profile_pack_template"),
    )
    init_pack_parser.set_defaults(handler=_handle_init_pack)

    check_pack_parser = subparsers.add_parser(
        "check-pack",
        help="Check profile-pack progress without requiring a complete PDF delivery yet.",
    )
    check_pack_parser.add_argument("package_dir", type=Path)
    check_pack_parser.add_argument("--bullet-policy", type=Path)
    check_pack_parser.set_defaults(handler=_handle_check_pack)

    approve_plan_parser = subparsers.add_parser(
        "approve-plan",
        help="Review a CVPlan summary and write a durable approval artifact.",
    )
    approve_plan_parser.add_argument("package_dir", type=Path)
    approve_plan_parser.add_argument("--reviewed-by", default="Human reviewer")
    approve_plan_parser.add_argument("--notes", default="")
    approve_plan_parser.add_argument(
        "--yes",
        action="store_true",
        help="Approve without an interactive confirmation prompt.",
    )
    approve_plan_parser.set_defaults(handler=_handle_approve_plan)

    build_pack_parser = subparsers.add_parser(
        "build-pack",
        help="Build draft_cv.yaml, cv.tex, cv.pdf, and validation_report.yaml.",
    )
    build_pack_parser.add_argument("package_dir", type=Path)
    build_pack_parser.add_argument("--bullet-policy", type=Path)
    build_pack_parser.add_argument(
        "--template",
        type=Path,
        default=Path("templates/latex/harvard_cv.tex"),
    )
    build_pack_parser.add_argument("--xelatex", default="xelatex")
    build_pack_parser.set_defaults(handler=_handle_build_pack)


def _handle_validate_profile(args: argparse.Namespace) -> ValidationReport:
    profile = load_profile_data(args.profile_path)
    return validate_profile(profile)


def _handle_validate_plan(args: argparse.Namespace) -> ValidationReport:
    profile = load_profile_data(args.profile_path)
    plan = load_cv_plan(args.plan_path)
    bullet_policy = (
        load_bullet_policy(args.bullet_policy) if args.bullet_policy is not None else None
    )
    return validate_cv_plan(plan, profile, bullet_policy)


def _handle_validate_jd_analysis(args: argparse.Namespace) -> ValidationReport:
    analysis = load_jd_analysis(args.analysis_path)
    return validate_jd_analysis(analysis)


def _handle_validate_draft_bullets(args: argparse.Namespace) -> ValidationReport:
    profile = load_profile_data(args.profile_path)
    plan = load_cv_plan(args.plan_path)
    draft_bullets = load_draft_bullets(args.draft_bullets_path)
    bullet_policy = (
        load_bullet_policy(args.bullet_policy) if args.bullet_policy is not None else None
    )
    return validate_draft_bullets(profile, plan, draft_bullets, bullet_policy)


def _handle_validate_draft_cv(args: argparse.Namespace) -> ValidationReport:
    profile = load_profile_data(args.profile_path)
    plan = load_cv_plan(args.plan_path)
    draft_cv = load_draft_cv(args.draft_cv_path)
    draft_bullets = (
        load_draft_bullets(args.draft_bullets) if args.draft_bullets is not None else None
    )
    return validate_draft_cv(profile, plan, draft_cv, draft_bullets)


def _handle_validate_latex(args: argparse.Namespace) -> ValidationReport:
    tex_content = args.tex_path.read_text(encoding="utf-8")
    draft_cv = load_draft_cv(args.draft_cv) if args.draft_cv is not None else None
    return validate_latex_document(tex_content, draft_cv)


def _handle_extract_jd(args: argparse.Namespace) -> None:
    jd_source = build_jd_source(args.pdf_path)
    yaml_text = _model_to_yaml(jd_source)
    _write_or_print_yaml(yaml_text, args.output)


def _handle_propose_plan(args: argparse.Namespace) -> None:
    profile = load_profile_data(args.profile_path)
    analysis = load_jd_analysis(args.analysis_path)
    aliases = load_alignment_aliases(args.aliases) if args.aliases is not None else None
    plan = propose_cv_plan(profile, analysis, aliases)
    yaml_text = _model_to_yaml(plan)
    _write_or_print_yaml(yaml_text, args.output)


def _handle_export_bullet_task(args: argparse.Namespace) -> None:
    profile = load_profile_data(args.profile_path)
    analysis = load_jd_analysis(args.analysis_path)
    plan = load_cv_plan(args.plan_path)
    _require_plan_approval_for_export(plan, args.allow_unapproved)
    bullet_policy = (
        load_bullet_policy(args.bullet_policy) if args.bullet_policy is not None else None
    )
    task = export_bullet_task(profile, analysis, plan, bullet_policy or _default_bullet_policy())
    _write_or_print_text(task, args.output)


def _handle_assemble_draft_cv(args: argparse.Namespace) -> None:
    profile = load_profile_data(args.profile_path)
    plan = load_cv_plan(args.plan_path)
    draft_bullets = load_draft_bullets(args.draft_bullets_path)
    bullet_policy = (
        load_bullet_policy(args.bullet_policy) if args.bullet_policy is not None else None
    )
    draft_cv = assemble_draft_cv(profile, plan, draft_bullets, bullet_policy)
    yaml_text = _model_to_yaml(draft_cv)
    _write_or_print_yaml(yaml_text, args.output)


def _handle_render_latex(args: argparse.Namespace) -> None:
    draft_cv = load_draft_cv(args.draft_cv_path)
    template_text = args.template.read_text(encoding="utf-8")
    tex_content = render_latex_cv(draft_cv, template_text)
    _write_or_print_text(tex_content, args.output)


def _handle_compile_pdf(args: argparse.Namespace) -> ValidationReport:
    draft_cv = load_draft_cv(args.draft_cv) if args.draft_cv is not None else None
    report = compile_latex_pdf(
        tex_path=args.tex_path,
        output_dir=args.output_dir,
        xelatex_path=args.xelatex,
        max_pages=args.max_pages,
        expected_links=expected_candidate_links(draft_cv) if draft_cv is not None else [],
    )
    _write_report_if_requested(report, args.report_output)
    return report


def _handle_validate_package(args: argparse.Namespace) -> ValidationReport:
    report = validate_application_package(
        package_dir=args.package_dir,
        options=PackageValidationOptions(
            bullet_policy_path=args.bullet_policy,
            tex_path=args.tex_path,
            pdf_path=args.pdf_path,
            compile_pdf=args.compile_pdf,
            xelatex_path=args.xelatex,
        ),
    )
    _write_report_if_requested(report, args.output)
    return report


def _handle_init_pack(args: argparse.Namespace) -> None:
    destination = initialize_profile_pack(
        args.package_name,
        destination_root=args.destination_root,
        template_dir=args.template,
    )
    print(f"created: {destination}")
    print("next: edit profile.yaml and jd_analysis.yaml, then run cvgen check-pack.")


def _handle_check_pack(args: argparse.Namespace) -> ValidationReport:
    return check_profile_pack(args.package_dir, args.bullet_policy)


def _handle_approve_plan(args: argparse.Namespace) -> None:
    plan_path = args.package_dir / "cv_plan.yaml"
    plan = load_cv_plan(plan_path)
    print(summarize_plan_for_review(plan))
    if not args.yes:
        answer = input("Approve this CV plan? [y/N] ").strip().lower()
        if answer not in {"y", "yes"}:
            raise PlanApprovalError("Plan approval cancelled.")
    approve_plan_file(plan_path, reviewed_by=args.reviewed_by, approval_notes=args.notes)
    print(f"approved: {plan_path}")


def _handle_build_pack(args: argparse.Namespace) -> ValidationReport:
    return build_profile_pack(
        args.package_dir,
        bullet_policy_path=args.bullet_policy,
        template_path=args.template,
        xelatex_path=args.xelatex,
    )


def _print_report(report: ValidationReport) -> None:
    print(f"status: {report.status.value}")
    if not report.reasons:
        return

    print("reasons:")
    for reason in report.reasons:
        print(f"- {reason}")


def _require_plan_approval_for_export(plan: object, allow_unapproved: bool) -> None:
    if not plan.human_review_required:
        return
    if plan.approval is not None and plan.approval.decision == "approved":
        return
    if allow_unapproved:
        return
    raise HumanApprovalError(
        "CVPlan requires human review before exporting a bullet task and has no "
        "approved PlanApproval artifact. Review selected projects, blocked skills, "
        "warnings, and bullet specs; then add approval.decision=approved or rerun "
        "with --allow-unapproved to explicitly bypass the durable approval gate."
    )


def _model_to_yaml(model: object) -> str:
    return yaml.safe_dump(
        model.model_dump(mode="json"),
        sort_keys=False,
        allow_unicode=True,
    )


def _write_or_print_yaml(yaml_text: str, output_path: Path | None) -> None:
    if output_path is None:
        print(yaml_text, end="")
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(yaml_text, encoding="utf-8")


def _write_or_print_text(text: str, output_path: Path | None) -> None:
    if output_path is None:
        print(text, end="")
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(text, encoding="utf-8")


def _write_report_if_requested(report: ValidationReport, output_path: Path | None) -> None:
    if output_path is None:
        return
    _write_or_print_yaml(_model_to_yaml(report), output_path)


def _default_bullet_policy() -> BulletPolicy:
    return BulletPolicy()


if __name__ == "__main__":
    raise SystemExit(main())
