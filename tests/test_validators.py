"""Tests for profile and CV plan validators."""

from pathlib import Path

import yaml

from cv_generator.loaders import load_bullet_policy
from cv_generator.schemas import CVPlan, DraftBulletSet, ProfileData, ReportStatus
from cv_generator.draft_bullet_validator import validate_draft_bullets
from cv_generator.validators import (
    validate_cv_plan,
    validate_profile,
)
from tests.fixture_helpers import load_demo_profile_plan_drafts_and_policy


def load_yaml(path):
    with open(path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def test_fictional_profile_passes_basic_policy():
    data = load_yaml("data/examples/fictional_profile.yaml")
    profile = ProfileData.model_validate(data)

    report = validate_profile(profile)

    assert report.status == ReportStatus.PASS


def test_fictional_cv_plan_omits_unjustified_contextual_skill_from_skills_section():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))

    report = validate_cv_plan(plan, profile)

    assert report.status == ReportStatus.PASS
    included_skill_ids = {item.skill_id for item in plan.included_skills}
    assert "pandas" not in included_skill_ids


def test_contextual_library_can_be_included_when_required_by_jd():
    profile_data = load_yaml("data/examples/fictional_profile.yaml")
    profile_data["skills"].append(
        {
            "id": "opencv",
            "name": "OpenCV",
            "category": "library",
            "evidence_refs": ["repo:fictional_signal_dashboard"],
            "display_policy": "contextual",
        }
    )
    profile = ProfileData.model_validate(profile_data)
    plan_data = load_yaml("data/examples/fictional_cv_plan.yaml")
    plan_data["included_skills"].append(
        {
            "skill_id": "opencv",
            "reason": "required_by_jd",
            "evidence_refs": ["repo:fictional_signal_dashboard"],
        }
    )
    plan = CVPlan.model_validate(plan_data)

    report = validate_cv_plan(plan, profile)

    assert report.status == ReportStatus.PASS


def test_cv_plan_section_order_must_match_profile_policy():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan_data = load_yaml("data/examples/fictional_cv_plan.yaml")
    plan_data["section_order"] = ["projects", "education", "experience", "skills", "languages"]
    plan = CVPlan.model_validate(plan_data)

    report = validate_cv_plan(plan, profile)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "section_order_matches_profile_policy" for check in report.hard_checks)


def test_cv_plan_blocks_unknown_skill():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan_data = load_yaml("data/examples/fictional_cv_plan.yaml")
    plan_data["included_skills"].append(
        {
            "skill_id": "nonexistent_skill",
            "reason": "core_track_skill",
            "evidence_refs": ["repo:fake"],
        }
    )
    plan = CVPlan.model_validate(plan_data)

    report = validate_cv_plan(plan, profile)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "included_skill_exists" for check in report.hard_checks)


def test_cv_plan_blocks_bullet_without_evidence():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan_data = load_yaml("data/examples/fictional_cv_plan.yaml")
    plan_data["bullet_specs"][0]["evidence_refs"] = []
    plan = CVPlan.model_validate(plan_data)

    report = validate_cv_plan(plan, profile)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "bullet_has_evidence" for check in report.hard_checks)


def test_cv_plan_warns_on_medium_inflation_risk():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan_data = load_yaml("data/examples/fictional_cv_plan.yaml")
    plan_data["bullet_specs"][0]["inflation_risk"] = "medium"
    plan = CVPlan.model_validate(plan_data)

    report = validate_cv_plan(plan, profile)

    assert report.status == ReportStatus.NEEDS_HUMAN_REVIEW
    assert report.human_review_required is True
    assert any(check.id == "inflation_risk_requires_review" for check in report.hard_checks)


def test_cv_plan_blocks_weak_bullet_action_with_policy():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan_data = load_yaml("data/examples/fictional_cv_plan.yaml")
    plan_data["bullet_specs"][0]["action"] = "Helped"
    plan = CVPlan.model_validate(plan_data)
    policy = load_bullet_policy(Path("config/bullet_policy.yaml"))

    report = validate_cv_plan(plan, profile, policy)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "bullet_action_is_specific" for check in report.hard_checks)


def test_cv_plan_blocks_bullet_claim_not_allowed_by_project():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan_data = load_yaml("data/examples/fictional_cv_plan.yaml")
    plan_data["bullet_specs"][0]["source_claims"] = [
        "Deployed a production monitoring platform."
    ]
    plan = CVPlan.model_validate(plan_data)
    policy = load_bullet_policy(Path("config/bullet_policy.yaml"))

    report = validate_cv_plan(plan, profile, policy)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "bullet_uses_allowed_claim" for check in report.hard_checks)


def test_cv_plan_with_rich_bullet_specs_passes_bullet_policy():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    policy = load_bullet_policy(Path("config/bullet_policy.yaml"))

    report = validate_cv_plan(plan, profile, policy)

    assert report.status == ReportStatus.PASS


def test_cv_plan_warns_when_human_review_lacks_approval_artifact():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan_data = load_yaml("data/examples/fictional_cv_plan.yaml")
    plan_data["human_review_required"] = True
    plan = CVPlan.model_validate(plan_data)

    report = validate_cv_plan(plan, profile)

    assert report.status == ReportStatus.NEEDS_HUMAN_REVIEW
    assert any(
        check.id == "plan_human_review_has_approval_artifact"
        for check in report.hard_checks
    )


def test_cv_plan_accepts_durable_human_approval_artifact():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan_data = load_yaml("data/examples/fictional_cv_plan.yaml")
    plan_data["human_review_required"] = True
    plan_data["approval"] = {
        "reviewed_by": "Jordan Reviewer",
        "reviewed_at": "2026-06-14T21:00:00Z",
        "decision": "approved",
        "approved_warnings": ["Demo warning reviewed."],
        "approval_notes": "Selected projects and blocked skills reviewed.",
    }
    plan = CVPlan.model_validate(plan_data)

    report = validate_cv_plan(plan, profile)

    assert report.status == ReportStatus.PASS
    assert any(check.id == "plan_human_review_approved" for check in report.hard_checks)


def test_cv_plan_blocks_rejected_human_approval_artifact():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan_data = load_yaml("data/examples/fictional_cv_plan.yaml")
    plan_data["human_review_required"] = True
    plan_data["approval"] = {
        "reviewed_by": "Jordan Reviewer",
        "reviewed_at": "2026-06-14T21:00:00Z",
        "decision": "needs_changes",
        "approved_warnings": [],
        "approval_notes": "Project selection needs another pass.",
    }
    plan = CVPlan.model_validate(plan_data)

    report = validate_cv_plan(plan, profile)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "plan_human_review_approved" for check in report.hard_checks)


def test_draft_bullets_example_passes_policy():
    profile, plan, draft_bullets, policy = load_demo_profile_plan_drafts_and_policy()

    report = validate_draft_bullets(profile, plan, draft_bullets, policy)

    assert report.status == ReportStatus.PASS


def test_draft_bullets_block_weak_opening_verb():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    draft_data = load_yaml("data/examples/fictional_draft_bullets.yaml")
    draft_data["draft_bullets"][0]["text"] = "Helped build a dashboard with Python."
    draft_bullets = DraftBulletSet.model_validate(draft_data)
    policy = load_bullet_policy(Path("config/bullet_policy.yaml"))

    report = validate_draft_bullets(profile, plan, draft_bullets, policy)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_bullet_action_is_specific" for check in report.hard_checks)


def test_draft_bullets_block_blocked_skill_in_text():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    draft_data = load_yaml("data/examples/fictional_draft_bullets.yaml")
    draft_data["draft_bullets"][0]["text"] = "Built a dashboard with Python and pandas."
    draft_bullets = DraftBulletSet.model_validate(draft_data)

    report = validate_draft_bullets(profile, plan, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_bullet_avoids_blocked_skills" for check in report.hard_checks)


def test_draft_bullets_block_unsupported_used_tool():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    draft_data = load_yaml("data/examples/fictional_draft_bullets.yaml")
    draft_data["draft_bullets"][0]["used_tools"] = ["Python", "Power BI"]
    draft_bullets = DraftBulletSet.model_validate(draft_data)

    report = validate_draft_bullets(profile, plan, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_bullet_tool_allowed_by_plan" for check in report.hard_checks)


def test_draft_bullets_block_missing_evidence():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    draft_data = load_yaml("data/examples/fictional_draft_bullets.yaml")
    draft_data["draft_bullets"][0]["evidence_refs"] = []
    draft_bullets = DraftBulletSet.model_validate(draft_data)

    report = validate_draft_bullets(profile, plan, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_bullet_has_evidence" for check in report.hard_checks)


def test_draft_bullets_block_claim_outside_spec():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    draft_data = load_yaml("data/examples/fictional_draft_bullets.yaml")
    draft_data["draft_bullets"][0]["used_claims"] = ["Deployed production analytics."]
    draft_bullets = DraftBulletSet.model_validate(draft_data)

    report = validate_draft_bullets(profile, plan, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_bullet_claim_matches_spec" for check in report.hard_checks)


def test_draft_bullets_block_missing_used_claims_for_project_bullets():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    draft_data = load_yaml("data/examples/fictional_draft_bullets.yaml")
    draft_data["draft_bullets"][0]["used_claims"] = []
    draft_bullets = DraftBulletSet.model_validate(draft_data)

    report = validate_draft_bullets(profile, plan, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(
        check.id == "draft_bullet_declares_used_claims"
        for check in report.hard_checks
    )


def test_draft_bullets_block_missing_plan_spec():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    draft_data = load_yaml("data/examples/fictional_draft_bullets.yaml")
    draft_data["draft_bullets"][0]["source_id"] = "proj_unknown"
    draft_bullets = DraftBulletSet.model_validate(draft_data)

    report = validate_draft_bullets(profile, plan, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_bullet_matches_plan" for check in report.hard_checks)
    assert any(check.id == "draft_bullet_covers_plan_spec" for check in report.hard_checks)


def test_draft_bullets_block_first_person_wording():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    draft_data = load_yaml("data/examples/fictional_draft_bullets.yaml")
    draft_data["draft_bullets"][0]["text"] = "Built my dashboard with Python."
    draft_bullets = DraftBulletSet.model_validate(draft_data)

    report = validate_draft_bullets(profile, plan, draft_bullets)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "draft_bullet_avoids_first_person" for check in report.hard_checks)


def test_draft_bullets_flag_agent_review_request():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    draft_data = load_yaml("data/examples/fictional_draft_bullets.yaml")
    draft_data["draft_bullets"][0]["needs_review"] = True
    draft_data["draft_bullets"][0]["review_notes"] = ["Confirm wording with candidate."]
    draft_bullets = DraftBulletSet.model_validate(draft_data)

    report = validate_draft_bullets(profile, plan, draft_bullets)

    assert report.status == ReportStatus.NEEDS_HUMAN_REVIEW
    assert any(check.id == "draft_bullet_needs_review" for check in report.hard_checks)
