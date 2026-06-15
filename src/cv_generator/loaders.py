"""YAML loading utilities for profile packs and CV plans."""

from __future__ import annotations

from pathlib import Path
from typing import TypeVar

import yaml
from pydantic import BaseModel

from cv_generator.schemas import (
    AlignmentAliases,
    BulletPolicy,
    CVPlan,
    DraftBulletSet,
    DraftCV,
    JDAnalysis,
    ProfileData,
)

ModelT = TypeVar("ModelT", bound=BaseModel)


class LoaderError(ValueError):
    """Raised when an input file cannot be loaded into the expected schema."""


def load_yaml_mapping(path: Path) -> dict:
    """Load a YAML file and require a top-level mapping."""
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
    except yaml.YAMLError as exc:
        raise LoaderError(f"Invalid YAML in {path}: {exc}") from exc

    if data is None:
        raise LoaderError(f"YAML file is empty: {path}")
    if not isinstance(data, dict):
        raise LoaderError(f"YAML top-level value must be a mapping: {path}")

    return data


def load_model_from_yaml(path: Path, model_type: type[ModelT]) -> ModelT:
    """Load a YAML mapping and validate it with a Pydantic model."""
    data = load_yaml_mapping(path)
    return model_type.model_validate(data)


def load_profile_data(path: Path) -> ProfileData:
    """Load candidate profile data from YAML."""
    return load_model_from_yaml(path, ProfileData)


def load_cv_plan(path: Path) -> CVPlan:
    """Load a CV plan from YAML."""
    return load_model_from_yaml(path, CVPlan)


def load_jd_analysis(path: Path) -> JDAnalysis:
    """Load job-description analysis data from YAML."""
    return load_model_from_yaml(path, JDAnalysis)


def load_alignment_aliases(path: Path) -> AlignmentAliases:
    """Load deterministic alignment aliases from YAML."""
    return load_model_from_yaml(path, AlignmentAliases)


def load_bullet_policy(path: Path) -> BulletPolicy:
    """Load editorial bullet-writing policy from YAML."""
    return load_model_from_yaml(path, BulletPolicy)


def load_draft_bullets(path: Path) -> DraftBulletSet:
    """Load drafted CV bullets from YAML."""
    return load_model_from_yaml(path, DraftBulletSet)


def load_draft_cv(path: Path) -> DraftCV:
    """Load assembled draft CV content from YAML."""
    return load_model_from_yaml(path, DraftCV)
