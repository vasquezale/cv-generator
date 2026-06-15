"""Tests for YAML loading utilities."""

from pathlib import Path

import pytest

from cv_generator.loaders import (
    LoaderError,
    load_alignment_aliases,
    load_bullet_policy,
    load_cv_plan,
    load_draft_bullets,
    load_draft_cv,
    load_jd_analysis,
    load_profile_data,
    load_yaml_mapping,
)
from cv_generator.schemas import (
    AlignmentAliases,
    BulletPolicy,
    CVPlan,
    DraftBulletSet,
    DraftCV,
    JDAnalysis,
    ProfileData,
)


def test_load_profile_data_from_example():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))

    assert isinstance(profile, ProfileData)
    assert profile.candidate.full_name == "Jordan Rivera"


def test_load_cv_plan_from_example():
    plan = load_cv_plan(Path("data/examples/fictional_cv_plan.yaml"))

    assert isinstance(plan, CVPlan)
    assert plan.company == "Fictional Analytics CR"


def test_load_jd_analysis_from_example():
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))

    assert isinstance(analysis, JDAnalysis)
    assert analysis.job.company == "Fictional Analytics CR"


def test_load_alignment_aliases_from_config():
    aliases = load_alignment_aliases(Path("config/alignment_aliases.yaml"))

    assert isinstance(aliases, AlignmentAliases)
    assert aliases.skill_aliases["dashboard reporting"] == ["dashboarding"]


def test_load_bullet_policy_from_config():
    policy = load_bullet_policy(Path("config/bullet_policy.yaml"))

    assert isinstance(policy, BulletPolicy)
    assert "helped" in policy.forbidden_weak_verbs
    assert "action" in policy.required_spec_fields


def test_load_draft_bullets_from_example():
    draft_bullets = load_draft_bullets(Path("data/examples/fictional_draft_bullets.yaml"))

    assert isinstance(draft_bullets, DraftBulletSet)
    assert draft_bullets.draft_bullets[0].source_id == "proj_signal_dashboard"


def test_load_draft_cv_from_example():
    draft_cv = load_draft_cv(Path("data/examples/fictional_draft_cv.yaml"))

    assert isinstance(draft_cv, DraftCV)
    assert draft_cv.projects[0].project_id == "proj_signal_dashboard"


def test_load_yaml_mapping_rejects_empty_file(tmp_path):
    path = tmp_path / "empty.yaml"
    path.write_text("", encoding="utf-8")

    with pytest.raises(LoaderError, match="empty"):
        load_yaml_mapping(path)


def test_load_yaml_mapping_rejects_non_mapping(tmp_path):
    path = tmp_path / "list.yaml"
    path.write_text("- one\n- two\n", encoding="utf-8")

    with pytest.raises(LoaderError, match="top-level"):
        load_yaml_mapping(path)
