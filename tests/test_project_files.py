"""Tests for repository-level project contracts and style assets."""

from pathlib import Path

from cv_generator.loaders import load_yaml_mapping
from cv_generator.schemas import CVPlan, DraftBulletSet, JDAnalysis, ProfileData


def test_style_contract_files_exist():
    required_paths = [
        Path("AGENTS.md"),
        Path("docs/cv_style_guide.md"),
        Path("docs/agent_workflow.md"),
        Path("config/alignment_aliases.yaml"),
        Path("config/bullet_policy.yaml"),
        Path("config/layout_policy.yaml"),
        Path("config/bold_keyword_policy.yaml"),
        Path("docs/agent_onboarding_guide.md"),
        Path("templates/latex/harvard_cv.tex"),
        Path("templates/profile_pack_template/README.md"),
        Path("templates/profile_pack_template/profile.yaml"),
        Path("templates/profile_pack_template/jd_analysis.yaml"),
        Path("templates/profile_pack_template/cv_plan.yaml"),
        Path("templates/profile_pack_template/draft_bullets.yaml"),
        Path("prompts/analyze_job_description.md"),
        Path("prompts/create_profile_pack.md"),
        Path("prompts/draft_bullets.md"),
        Path("prompts/fix_validation_errors.md"),
        Path("prompts/interview_candidate.md"),
        Path("Makefile"),
    ]

    for path in required_paths:
        assert path.is_file(), f"Missing required project file: {path}"


def test_style_policy_yaml_files_are_mappings():
    for path in [
        Path("config/layout_policy.yaml"),
        Path("config/bold_keyword_policy.yaml"),
        Path("config/alignment_aliases.yaml"),
        Path("config/bullet_policy.yaml"),
    ]:
        data = load_yaml_mapping(path)
        assert data


def test_latex_template_contains_canonical_macros():
    template = Path("templates/latex/harvard_cv.tex").read_text(encoding="utf-8")

    for macro in [
        "\\cvname",
        "\\cvcontact",
        "\\sectionline",
        "\\roleentry",
        "\\projectcontext",
        "\\projecttitle",
        "tightitemize",
    ]:
        assert macro in template


def test_profile_pack_template_files_match_public_contracts():
    template_dir = Path("templates/profile_pack_template")

    ProfileData.model_validate(load_yaml_mapping(template_dir / "profile.yaml"))
    JDAnalysis.model_validate(load_yaml_mapping(template_dir / "jd_analysis.yaml"))
    CVPlan.model_validate(load_yaml_mapping(template_dir / "cv_plan.yaml"))
    DraftBulletSet.model_validate(load_yaml_mapping(template_dir / "draft_bullets.yaml"))


def test_second_fictional_profile_files_match_public_contracts():
    ProfileData.model_validate(load_yaml_mapping(Path("data/examples/second_profile.yaml")))
    JDAnalysis.model_validate(
        load_yaml_mapping(Path("data/examples/second_jd_analysis.yaml"))
    )
    CVPlan.model_validate(load_yaml_mapping(Path("data/examples/second_cv_plan.yaml")))
    DraftBulletSet.model_validate(
        load_yaml_mapping(Path("data/examples/second_draft_bullets.yaml"))
    )
