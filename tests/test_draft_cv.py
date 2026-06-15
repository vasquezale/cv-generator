"""Tests for DraftCV assembly and validation."""

import pytest

from cv_generator.draft_cv_assembler import DraftCVAssemblyError, assemble_draft_cv
from cv_generator.draft_cv_validator import validate_draft_cv
from cv_generator.schemas import DraftCV, ReportStatus
from tests.fixture_helpers import load_demo_profile_plan_drafts_and_policy, load_yaml


def load_demo_inputs():
    return load_demo_profile_plan_drafts_and_policy()


def test_assemble_draft_cv_from_valid_inputs():
    profile, plan, draft_bullets, policy = load_demo_inputs()

    draft_cv = assemble_draft_cv(profile, plan, draft_bullets, policy)

    assert draft_cv.company == "Fictional Analytics CR"
    assert draft_cv.section_order == profile.preferences.section_order
    assert draft_cv.education[0].education_id == "edu_tec"
    assert draft_cv.projects[0].project_id == "proj_signal_dashboard"
    assert draft_cv.projects[0].bullets == [draft_bullets.draft_bullets[0].text]
    assert draft_cv.experience[0].experience_id == "exp_lab_assistant"
    assert draft_cv.experience[0].bullets == []
    assert [group.category for group in draft_cv.skill_groups] == ["programming", "analysis"]


def test_assemble_draft_cv_preserves_multiple_bullets_per_source():
    profile, plan, draft_bullets, policy = load_demo_inputs()
    plan.bullet_specs.append(plan.bullet_specs[0].model_copy(update={"bullet_id": "second"}))
    draft_bullets.draft_bullets.append(
        draft_bullets.draft_bullets[0].model_copy(
            update={
                "bullet_id": "second",
                "text": "Summarized signal quality trends for technical review.",
            }
        )
    )

    draft_cv = assemble_draft_cv(profile, plan, draft_bullets, policy)

    assert draft_cv.projects[0].bullets == [
        draft_bullets.draft_bullets[0].text,
        "Summarized signal quality trends for technical review.",
    ]


def test_assemble_draft_cv_blocks_invalid_draft_bullets():
    profile, plan, draft_bullets, policy = load_demo_inputs()
    draft_bullets.draft_bullets[0].text = "Helped build a dashboard with Python."

    with pytest.raises(DraftCVAssemblyError, match="must pass validation"):
        assemble_draft_cv(profile, plan, draft_bullets, policy)


def test_validate_draft_cv_example_passes():
    profile, plan, draft_bullets, _policy = load_demo_inputs()
    draft_cv = DraftCV.model_validate(load_yaml("data/examples/fictional_draft_cv.yaml"))

    report = validate_draft_cv(profile, plan, draft_cv, draft_bullets)

    assert report.status == ReportStatus.PASS


def test_validate_draft_cv_blocks_section_order_drift():
    profile, plan, draft_bullets, _policy = load_demo_inputs()
    draft_data = load_yaml("data/examples/fictional_draft_cv.yaml")
    draft_data["section_order"] = ["projects", "education", "experience", "skills", "languages"]
    draft_cv = DraftCV.model_validate(draft_data)

    report = validate_draft_cv(profile, plan, draft_cv, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_cv_section_order_matches_plan" for check in report.hard_checks)


def test_validate_draft_cv_blocks_unplanned_project():
    profile, plan, draft_bullets, _policy = load_demo_inputs()
    draft_data = load_yaml("data/examples/fictional_draft_cv.yaml")
    draft_data["projects"][0]["project_id"] = "proj_unknown"
    draft_cv = DraftCV.model_validate(draft_data)

    report = validate_draft_cv(profile, plan, draft_cv, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_cv_projects_match_plan" for check in report.hard_checks)
    assert any(check.id == "draft_cv_project_exists" for check in report.hard_checks)


def test_validate_draft_cv_blocks_skill_not_in_plan():
    profile, plan, draft_bullets, _policy = load_demo_inputs()
    draft_data = load_yaml("data/examples/fictional_draft_cv.yaml")
    draft_data["skill_groups"][0]["skills"].append("pandas")
    draft_cv = DraftCV.model_validate(draft_data)

    report = validate_draft_cv(profile, plan, draft_cv, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_cv_skills_match_plan" for check in report.hard_checks)


def test_validate_draft_cv_blocks_bullet_text_drift():
    profile, plan, draft_bullets, _policy = load_demo_inputs()
    draft_data = load_yaml("data/examples/fictional_draft_cv.yaml")
    draft_data["projects"][0]["bullets"] = ["Built a different bullet."]
    draft_cv = DraftCV.model_validate(draft_data)

    report = validate_draft_cv(profile, plan, draft_cv, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(
        check.id == "draft_cv_bullets_match_validated_drafts"
        for check in report.hard_checks
    )


def test_validate_draft_cv_accepts_multiple_validated_bullets_per_source():
    profile, plan, draft_bullets, _policy = load_demo_inputs()
    plan.bullet_specs.append(plan.bullet_specs[0].model_copy(update={"bullet_id": "second"}))
    draft_bullets.draft_bullets.append(
        draft_bullets.draft_bullets[0].model_copy(
            update={
                "bullet_id": "second",
                "text": "Summarized signal quality trends for technical review.",
            }
        )
    )
    draft_cv = assemble_draft_cv(profile, plan, draft_bullets)

    report = validate_draft_cv(profile, plan, draft_cv, draft_bullets)

    assert report.status == ReportStatus.PASS


def test_validate_draft_cv_blocks_missing_education():
    profile, plan, draft_bullets, _policy = load_demo_inputs()
    draft_data = load_yaml("data/examples/fictional_draft_cv.yaml")
    draft_data["education"] = []
    draft_cv = DraftCV.model_validate(draft_data)

    report = validate_draft_cv(profile, plan, draft_cv, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_cv_has_education" for check in report.hard_checks)
