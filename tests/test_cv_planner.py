"""Tests for deterministic CV plan proposal."""

from pathlib import Path

import yaml

from cv_generator.cli import main
from cv_generator.cv_planner import propose_cv_plan
from cv_generator.loaders import load_alignment_aliases, load_jd_analysis, load_profile_data
from cv_generator.schemas import AlignmentAliases, ReportStatus, Skill
from cv_generator.validators import validate_cv_plan
from tests.cli_helpers import propose_plan_with_aliases_args


def test_propose_cv_plan_generates_valid_plan_from_demo_inputs():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))

    plan = propose_cv_plan(profile, analysis)
    report = validate_cv_plan(plan, profile)

    assert report.status == ReportStatus.NEEDS_HUMAN_REVIEW
    check_ids = {check.id for check in report.hard_checks}
    assert "plan_human_review_has_approval_artifact" in check_ids
    assert plan.company == "Fictional Analytics CR"
    assert plan.role_title == "Data Analytics Intern"
    assert plan.selected_track == "data_analytics"


def test_propose_cv_plan_respects_profile_preferences():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))

    plan = propose_cv_plan(profile, analysis)

    assert plan.section_order == profile.preferences.section_order
    assert plan.section_order[0] == "education"
    assert plan.template_style == "harvard"
    assert plan.include_summary is False
    assert plan.include_target_role is False


def test_propose_cv_plan_selects_project_and_bullet_spec_with_evidence():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))

    plan = propose_cv_plan(profile, analysis)

    selected_project_ids = {project.project_id for project in plan.selected_projects}
    assert "proj_signal_dashboard" in selected_project_ids
    assert plan.bullet_specs
    assert all(bullet.evidence_refs for bullet in plan.bullet_specs)
    assert all(bullet.inflation_risk == "low" for bullet in plan.bullet_specs)
    assert all(bullet.source_claims for bullet in plan.bullet_specs)
    assert all(bullet.recruiter_context for bullet in plan.bullet_specs)
    assert all(bullet.technical_context for bullet in plan.bullet_specs)
    assert all(bullet.quality_notes for bullet in plan.bullet_specs)


def test_propose_cv_plan_includes_supported_skills_and_omits_contextual_noise():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))

    plan = propose_cv_plan(profile, analysis)
    included_skill_ids = {skill.skill_id for skill in plan.included_skills}

    assert "python" in included_skill_ids
    assert "data_analysis" in included_skill_ids
    assert "pandas" not in included_skill_ids


def test_propose_cv_plan_blocks_unsupported_jd_skills():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))

    plan = propose_cv_plan(profile, analysis)
    blocked_skill_names = {skill.skill_name for skill in plan.blocked_skills}

    assert {"SQL", "Power BI", "dashboard reporting"}.issubset(blocked_skill_names)
    assert plan.human_review_required is True
    assert plan.warnings


def test_propose_cv_plan_uses_aliases_for_supported_jd_skills():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))
    aliases = load_alignment_aliases(Path("config/alignment_aliases.yaml"))

    plan = propose_cv_plan(profile, analysis, aliases)
    included_skill_ids = {skill.skill_id for skill in plan.included_skills}
    blocked_skill_names = {skill.skill_name for skill in plan.blocked_skills}
    project_alignment = plan.selected_projects[0].jd_alignment

    assert "dashboarding" in included_skill_ids
    assert "dashboard reporting" not in blocked_skill_names
    assert "dashboard reporting via dashboarding" in project_alignment
    assert any("dashboard reporting matched via alias" in warning for warning in plan.warnings)


def test_propose_cv_plan_blocks_alias_target_without_profile_skill():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))
    aliases = AlignmentAliases(skill_aliases={"dashboard reporting": ["missing_skill"]})

    plan = propose_cv_plan(profile, analysis, aliases)
    blocked_skill_names = {skill.skill_name for skill in plan.blocked_skills}

    assert "dashboard reporting" in blocked_skill_names


def test_propose_cv_plan_blocks_alias_target_without_evidence():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))
    aliases = load_alignment_aliases(Path("config/alignment_aliases.yaml"))
    for skill in profile.skills:
        if skill.id == "dashboarding":
            skill.evidence_refs = []

    plan = propose_cv_plan(profile, analysis, aliases)
    blocked_skill_names = {skill.skill_name for skill in plan.blocked_skills}

    assert "dashboard reporting" in blocked_skill_names


def test_propose_cv_plan_does_not_treat_c_as_cpp():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    profile.skills.append(
        Skill(
            id="c",
            name="C",
            category="programming",
            evidence_refs=["repo:embedded_lab"],
        )
    )
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))
    analysis.requirements.must_have_skills = ["C++"]
    analysis.requirements.nice_to_have_skills = []
    analysis.requirements.tools_explicitly_mentioned = ["C++"]

    plan = propose_cv_plan(profile, analysis)
    included_skill_ids = {skill.skill_id for skill in plan.included_skills}
    blocked_skill_names = {skill.skill_name for skill in plan.blocked_skills}

    assert "c" not in included_skill_ids
    assert "C++" in blocked_skill_names


def test_propose_cv_plan_matches_cpp_when_profile_has_cpp():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    profile.skills.extend(
        [
            Skill(
                id="c",
                name="C",
                category="programming",
                evidence_refs=["repo:embedded_lab"],
            ),
            Skill(
                id="cpp",
                name="C++",
                category="programming",
                evidence_refs=["repo:cpp_lab"],
            ),
        ]
    )
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))
    analysis.requirements.must_have_skills = ["C++"]
    analysis.requirements.nice_to_have_skills = []
    analysis.requirements.tools_explicitly_mentioned = ["C++"]

    plan = propose_cv_plan(profile, analysis)
    included_skill_ids = {skill.skill_id for skill in plan.included_skills}
    blocked_skill_names = {skill.skill_name for skill in plan.blocked_skills}

    assert "cpp" in included_skill_ids
    assert "c" not in included_skill_ids
    assert "C++" not in blocked_skill_names


def test_propose_plan_cli_output_can_be_loaded_as_yaml(capsys):
    exit_code = main(
        [
            "propose-plan",
            "data/examples/fictional_profile.yaml",
            "data/examples/fictional_jd_analysis.yaml",
        ]
    )

    captured = capsys.readouterr()
    data = yaml.safe_load(captured.out)
    assert exit_code == 0
    assert data["company"] == "Fictional Analytics CR"
    assert data["section_order"][0] == "education"


def test_propose_plan_cli_accepts_aliases(capsys):
    exit_code = main(
        propose_plan_with_aliases_args()
    )

    captured = capsys.readouterr()
    data = yaml.safe_load(captured.out)
    included_skill_ids = {skill["skill_id"] for skill in data["included_skills"]}
    blocked_skill_names = {skill["skill_name"] for skill in data["blocked_skills"]}
    assert exit_code == 0
    assert "dashboarding" in included_skill_ids
    assert "dashboard reporting" not in blocked_skill_names
