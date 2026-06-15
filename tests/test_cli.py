"""Tests for the command-line interface."""

import os
import shutil
import sys
from pathlib import Path

import yaml

from cv_generator.cli import main
from tests.cli_helpers import propose_plan_with_aliases_args
from tests.pdf_helpers import write_pdf


def test_cli_validate_profile_passes(capsys):
    exit_code = main(["validate-profile", "data/examples/fictional_profile.yaml"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "status: pass" in captured.out


def test_cli_validate_plan_passes(capsys):
    exit_code = main(
        [
            "validate-plan",
            "data/examples/fictional_profile.yaml",
            "data/examples/fictional_cv_plan.yaml",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "status: pass" in captured.out


def test_cli_validate_jd_analysis_passes(capsys):
    exit_code = main(["validate-jd-analysis", "data/examples/fictional_jd_analysis.yaml"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "status: pass" in captured.out


def test_cli_validate_draft_bullets_passes(capsys):
    exit_code = main(
        [
            "validate-draft-bullets",
            "data/examples/fictional_profile.yaml",
            "data/examples/fictional_cv_plan.yaml",
            "data/examples/fictional_draft_bullets.yaml",
            "--bullet-policy",
            "config/bullet_policy.yaml",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "status: pass" in captured.out


def test_cli_validate_draft_cv_passes(capsys):
    exit_code = main(
        [
            "validate-draft-cv",
            "data/examples/fictional_profile.yaml",
            "data/examples/fictional_cv_plan.yaml",
            "data/examples/fictional_draft_cv.yaml",
            "--draft-bullets",
            "data/examples/fictional_draft_bullets.yaml",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "status: pass" in captured.out


def test_cli_missing_file_returns_usage_error(capsys):
    exit_code = main(["validate-profile", "missing.yaml"])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "error:" in captured.err


def test_cli_extract_jd_prints_yaml(tmp_path, capsys):
    pdf_path = write_pdf(tmp_path / "job.pdf", "Validation Engineer Intern")

    exit_code = main(["extract-jd", str(pdf_path)])

    captured = capsys.readouterr()
    data = yaml.safe_load(captured.out)
    assert exit_code == 0
    assert data["source_type"] == "pdf"
    assert data["original_filename"] == "job.pdf"
    assert "Validation Engineer Intern" in data["extracted_text"]


def test_cli_extract_jd_writes_yaml(tmp_path, capsys):
    pdf_path = write_pdf(tmp_path / "job.pdf", "Data Analyst Intern")
    output_path = tmp_path / "outputs" / "jd_source.yaml"

    exit_code = main(["extract-jd", str(pdf_path), "--output", str(output_path)])

    captured = capsys.readouterr()
    data = yaml.safe_load(output_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert captured.out == ""
    assert data["source_path"] == str(pdf_path)
    assert "Data Analyst Intern" in data["extracted_text"]


def test_cli_export_bullet_task_writes_markdown(tmp_path, capsys):
    plan_path = tmp_path / "plan.yaml"
    task_path = tmp_path / "bullet_task.md"
    main(propose_plan_with_aliases_args(plan_path))

    exit_code = main(
        [
            "export-bullet-task",
            "data/examples/fictional_profile.yaml",
            "data/examples/fictional_jd_analysis.yaml",
            str(plan_path),
            "--bullet-policy",
            "config/bullet_policy.yaml",
            "--allow-unapproved",
            "--output",
            str(task_path),
        ]
    )

    captured = capsys.readouterr()
    task = task_path.read_text(encoding="utf-8")
    assert exit_code == 0
    assert captured.out == ""
    assert "# Bullet Writing Task" in task
    assert "forbidden_weak_verbs" in task
    assert "Do not mention `blocked_skills`" in task
    assert "disallowed_contextual_tools" in task


def test_cli_export_bullet_task_blocks_unapproved_plan(tmp_path, capsys):
    plan_path = tmp_path / "plan.yaml"
    task_path = tmp_path / "bullet_task.md"
    main(propose_plan_with_aliases_args(plan_path))

    exit_code = main(
        [
            "export-bullet-task",
            "data/examples/fictional_profile.yaml",
            "data/examples/fictional_jd_analysis.yaml",
            str(plan_path),
            "--bullet-policy",
            "config/bullet_policy.yaml",
            "--output",
            str(task_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "requires human review" in captured.err
    assert not task_path.exists()


def test_cli_export_bullet_task_allows_reviewed_plan_without_override(tmp_path, capsys):
    plan_path = tmp_path / "reviewed_plan.yaml"
    task_path = tmp_path / "bullet_task.md"
    plan_data = yaml.safe_load(
        Path("data/examples/fictional_cv_plan.yaml").read_text(encoding="utf-8")
    )
    plan_data["human_review_required"] = False
    plan_path.write_text(yaml.safe_dump(plan_data, sort_keys=False), encoding="utf-8")

    exit_code = main(
        [
            "export-bullet-task",
            "data/examples/fictional_profile.yaml",
            "data/examples/fictional_jd_analysis.yaml",
            str(plan_path),
            "--bullet-policy",
            "config/bullet_policy.yaml",
            "--output",
            str(task_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.err == ""
    assert task_path.exists()


def test_cli_export_bullet_task_accepts_durable_plan_approval(tmp_path, capsys):
    plan_path = tmp_path / "approved_plan.yaml"
    task_path = tmp_path / "bullet_task.md"
    main(propose_plan_with_aliases_args(plan_path))
    plan_data = yaml.safe_load(plan_path.read_text(encoding="utf-8"))
    plan_data["approval"] = {
        "reviewed_by": "Jordan Reviewer",
        "reviewed_at": "2026-06-14T21:00:00Z",
        "decision": "approved",
        "approved_warnings": plan_data.get("warnings", []),
        "approval_notes": "Selected projects, blocked skills, and warnings reviewed.",
    }
    plan_path.write_text(yaml.safe_dump(plan_data, sort_keys=False), encoding="utf-8")

    exit_code = main(
        [
            "export-bullet-task",
            "data/examples/fictional_profile.yaml",
            "data/examples/fictional_jd_analysis.yaml",
            str(plan_path),
            "--bullet-policy",
            "config/bullet_policy.yaml",
            "--output",
            str(task_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.err == ""
    assert task_path.exists()


def test_cli_assemble_draft_cv_writes_yaml(tmp_path, capsys):
    output_path = tmp_path / "draft_cv.yaml"

    exit_code = main(
        [
            "assemble-draft-cv",
            "data/examples/fictional_profile.yaml",
            "data/examples/fictional_cv_plan.yaml",
            "data/examples/fictional_draft_bullets.yaml",
            "--bullet-policy",
            "config/bullet_policy.yaml",
            "--output",
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    data = yaml.safe_load(output_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert captured.out == ""
    assert data["projects"][0]["project_id"] == "proj_signal_dashboard"
    assert data["skill_groups"][0]["skills"] == ["Python"]


def test_cli_render_latex_writes_tex(tmp_path, capsys):
    output_path = tmp_path / "draft_cv.tex"

    exit_code = main(
        [
            "render-latex",
            "data/examples/fictional_draft_cv.yaml",
            "--output",
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    tex = output_path.read_text(encoding="utf-8")
    assert exit_code == 0
    assert captured.out == ""
    assert r"\cvname{JORDAN RIVERA}" in tex
    assert "<<SECTIONS>>" not in tex


def test_cli_validate_latex_passes_rendered_tex(tmp_path, capsys):
    output_path = tmp_path / "draft_cv.tex"
    main(
        [
            "render-latex",
            "data/examples/fictional_draft_cv.yaml",
            "--output",
            str(output_path),
        ]
    )

    exit_code = main(
        [
            "validate-latex",
            str(output_path),
            "--draft-cv",
            "data/examples/fictional_draft_cv.yaml",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "status: pass" in captured.out


def test_cli_compile_pdf_with_fake_xelatex_writes_checked_pdf(tmp_path, capsys):
    tex_path = tmp_path / "draft_cv.tex"
    fake_xelatex = _write_fake_xelatex(tmp_path / "fake_xelatex.py")
    main(
        [
            "render-latex",
            "data/examples/fictional_draft_cv.yaml",
            "--output",
            str(tex_path),
        ]
    )

    exit_code = main(
        [
            "compile-pdf",
            str(tex_path),
            "--draft-cv",
            "data/examples/fictional_draft_cv.yaml",
            "--output-dir",
            str(tmp_path),
            "--xelatex",
            str(fake_xelatex),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "status: pass" in captured.out
    assert tex_path.with_suffix(".pdf").exists()


def test_cli_validate_package_compiles_and_writes_report(tmp_path, capsys):
    package_dir = tmp_path / "application_package"
    package_dir.mkdir()
    for source_name, target_name in {
        "fictional_profile.yaml": "profile.yaml",
        "fictional_jd_analysis.yaml": "jd_analysis.yaml",
        "fictional_cv_plan.yaml": "cv_plan.yaml",
        "fictional_draft_bullets.yaml": "draft_bullets.yaml",
        "fictional_draft_cv.yaml": "draft_cv.yaml",
    }.items():
        source = Path("data/examples") / source_name
        target = package_dir / target_name
        target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")

    tex_path = package_dir / "cv.tex"
    report_path = package_dir / "validation_report.yaml"
    fake_xelatex = _write_fake_xelatex(tmp_path / "fake_xelatex.py")
    main(["render-latex", str(package_dir / "draft_cv.yaml"), "--output", str(tex_path)])

    exit_code = main(
        [
            "validate-package",
            str(package_dir),
            "--bullet-policy",
            "config/bullet_policy.yaml",
            "--compile-pdf",
            "--xelatex",
            str(fake_xelatex),
            "--output",
            str(report_path),
        ]
    )

    captured = capsys.readouterr()
    report = yaml.safe_load(report_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert "status: pass" in captured.out
    assert report["status"] == "pass"
    assert (package_dir / "cv.pdf").exists()


def test_cli_init_pack_creates_private_template_copy(tmp_path, capsys):
    destination_root = tmp_path / "private"

    exit_code = main(
        [
            "init-pack",
            "sam_devices_validation",
            "--destination-root",
            str(destination_root),
        ]
    )

    captured = capsys.readouterr()
    package_dir = destination_root / "sam_devices_validation"
    assert exit_code == 0
    assert "created:" in captured.out
    assert (package_dir / "profile.yaml").exists()
    assert (package_dir / "jd_analysis.yaml").exists()


def test_cli_init_pack_blocks_existing_package(tmp_path, capsys):
    destination_root = tmp_path / "private"
    main(["init-pack", "existing_pack", "--destination-root", str(destination_root)])

    exit_code = main(["init-pack", "existing_pack", "--destination-root", str(destination_root)])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "already exists" in captured.err


def test_cli_check_pack_reports_partial_package_without_failure(tmp_path, capsys):
    package_dir = tmp_path / "partial_package"
    package_dir.mkdir()
    shutil.copy("data/examples/fictional_profile.yaml", package_dir / "profile.yaml")
    shutil.copy("data/examples/fictional_jd_analysis.yaml", package_dir / "jd_analysis.yaml")
    shutil.copy("data/examples/fictional_cv_plan.yaml", package_dir / "cv_plan.yaml")

    exit_code = main(
        [
            "check-pack",
            str(package_dir),
            "--bullet-policy",
            "config/bullet_policy.yaml",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "status: needs_human_review" in captured.out
    assert "draft_bullets.yaml" in captured.out
    assert "cv.pdf" in captured.out


def test_cli_approve_plan_writes_durable_approval(tmp_path, capsys):
    package_dir = tmp_path / "approval_package"
    package_dir.mkdir()
    shutil.copy("data/examples/fictional_cv_plan.yaml", package_dir / "cv_plan.yaml")
    plan_data = yaml.safe_load((package_dir / "cv_plan.yaml").read_text(encoding="utf-8"))
    plan_data["human_review_required"] = True
    plan_data.pop("approval", None)
    (package_dir / "cv_plan.yaml").write_text(
        yaml.safe_dump(plan_data, sort_keys=False),
        encoding="utf-8",
    )

    exit_code = main(
        [
            "approve-plan",
            str(package_dir),
            "--reviewed-by",
            "Test Reviewer",
            "--notes",
            "Reviewed in test.",
            "--yes",
        ]
    )

    captured = capsys.readouterr()
    approved = yaml.safe_load((package_dir / "cv_plan.yaml").read_text(encoding="utf-8"))
    assert exit_code == 0
    assert "approved:" in captured.out
    assert approved["approval"]["reviewed_by"] == "Test Reviewer"
    assert approved["approval"]["decision"] == "approved"
    assert approved["approval"]["approval_notes"] == "Reviewed in test."


def test_cli_build_pack_writes_delivery_artifacts(tmp_path, capsys):
    package_dir = _copy_example_package(
        tmp_path / "build_package",
        profile="fictional_profile.yaml",
        jd_analysis="fictional_jd_analysis.yaml",
        cv_plan="fictional_cv_plan.yaml",
        draft_bullets="fictional_draft_bullets.yaml",
    )
    fake_xelatex = _write_fake_xelatex(tmp_path / "fake_xelatex.py")

    exit_code = main(
        [
            "build-pack",
            str(package_dir),
            "--bullet-policy",
            "config/bullet_policy.yaml",
            "--xelatex",
            str(fake_xelatex),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "status: pass" in captured.out
    assert (package_dir / "draft_cv.yaml").exists()
    assert (package_dir / "cv.tex").exists()
    assert (package_dir / "cv.pdf").exists()
    assert (package_dir / "validation_report.yaml").exists()


def test_cli_second_fictional_profile_validates_end_to_end(capsys):
    cases = [
        ["validate-profile", "data/examples/second_profile.yaml"],
        ["validate-jd-analysis", "data/examples/second_jd_analysis.yaml"],
        [
            "validate-plan",
            "data/examples/second_profile.yaml",
            "data/examples/second_cv_plan.yaml",
            "--bullet-policy",
            "config/bullet_policy.yaml",
        ],
        [
            "validate-draft-bullets",
            "data/examples/second_profile.yaml",
            "data/examples/second_cv_plan.yaml",
            "data/examples/second_draft_bullets.yaml",
            "--bullet-policy",
            "config/bullet_policy.yaml",
        ],
    ]

    for args in cases:
        assert main(args) == 0

    captured = capsys.readouterr()
    assert "status: pass" in captured.out


def _copy_example_package(
    package_dir: Path,
    *,
    profile: str,
    jd_analysis: str,
    cv_plan: str,
    draft_bullets: str,
) -> Path:
    package_dir.mkdir()
    for source_name, target_name in {
        profile: "profile.yaml",
        jd_analysis: "jd_analysis.yaml",
        cv_plan: "cv_plan.yaml",
        draft_bullets: "draft_bullets.yaml",
    }.items():
        shutil.copy(Path("data/examples") / source_name, package_dir / target_name)
    return package_dir


def _write_fake_xelatex(path: Path) -> Path:
    path.write_text(
        f"""#!{sys.executable}
import sys
from pathlib import Path

import fitz

args = sys.argv[1:]
output_dir = Path(args[args.index("-output-directory") + 1])
tex_path = Path(args[-1])
pdf_path = output_dir / tex_path.with_suffix(".pdf").name
document = fitz.open()
page = document.new_page()
page.insert_text((72, 72), "Jordan Rivera Signal Quality Dashboard Python")
for index, uri in enumerate([
    "https://www.linkedin.com/in/example",
    "https://github.com/example",
]):
    rect = fitz.Rect(72, 96 + index * 24, 360, 114 + index * 24)
    page.insert_link({{"kind": fitz.LINK_URI, "from": rect, "uri": uri}})
document.save(pdf_path)
document.close()
""",
        encoding="utf-8",
    )
    path.chmod(path.stat().st_mode | os.X_OK)
    return path
