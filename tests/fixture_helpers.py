"""Shared test fixtures for demo CV Generator inputs."""

from pathlib import Path

import yaml

from cv_generator.loaders import load_bullet_policy
from cv_generator.schemas import CVPlan, DraftBulletSet, ProfileData


def load_yaml(path):
    with open(path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_demo_profile_plan_drafts_and_policy():
    profile = ProfileData.model_validate(load_yaml("data/examples/fictional_profile.yaml"))
    plan = CVPlan.model_validate(load_yaml("data/examples/fictional_cv_plan.yaml"))
    draft_bullets = DraftBulletSet.model_validate(
        load_yaml("data/examples/fictional_draft_bullets.yaml")
    )
    policy = load_bullet_policy(Path("config/bullet_policy.yaml"))
    return profile, plan, draft_bullets, policy
