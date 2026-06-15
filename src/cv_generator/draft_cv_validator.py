"""Validation for assembled DraftCV content."""

from __future__ import annotations

from cv_generator.schemas import (
    CVPlan,
    CheckStatus,
    DraftBulletSet,
    DraftCV,
    ProfileData,
    ValidationCheck,
    ValidationReport,
)
from cv_generator.validation_reports import report_from_checks


def validate_draft_cv(
    profile: ProfileData,
    plan: CVPlan,
    draft_cv: DraftCV,
    draft_bullets: DraftBulletSet | None = None,
) -> ValidationReport:
    """Validate assembled DraftCV content against profile and CVPlan."""
    checks: list[ValidationCheck] = []
    checks.extend(_draft_cv_metadata_checks(profile, plan, draft_cv))
    checks.extend(_draft_cv_section_checks(profile, plan, draft_cv))
    checks.extend(_draft_cv_project_checks(profile, plan, draft_cv, draft_bullets))
    checks.extend(_draft_cv_experience_checks(profile, plan, draft_cv, draft_bullets))
    checks.extend(_draft_cv_skill_checks(profile, plan, draft_cv))
    return report_from_checks(checks)


def _draft_cv_metadata_checks(
    profile: ProfileData,
    plan: CVPlan,
    draft_cv: DraftCV,
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    if draft_cv.candidate != profile.candidate:
        checks.append(
            ValidationCheck(
                id="draft_cv_candidate_matches_profile",
                status=CheckStatus.FAIL,
                message="DraftCV candidate data does not match ProfileData.",
                affected_section="candidate",
            )
        )
    if draft_cv.template_style != plan.template_style:
        checks.append(
            ValidationCheck(
                id="draft_cv_template_matches_plan",
                status=CheckStatus.FAIL,
                message="DraftCV template style does not match CVPlan.",
                affected_section="template_style",
            )
        )
    if draft_cv.target_language != plan.target_language:
        checks.append(
            ValidationCheck(
                id="draft_cv_language_matches_plan",
                status=CheckStatus.FAIL,
                message="DraftCV target language does not match CVPlan.",
                affected_section="target_language",
            )
        )
    if draft_cv.include_summary:
        checks.append(
            ValidationCheck(
                id="draft_cv_summary_disabled",
                status=CheckStatus.FAIL,
                message="DraftCV includes summary while current policy disables it.",
                affected_section="summary",
            )
        )
    if draft_cv.include_target_role:
        checks.append(
            ValidationCheck(
                id="draft_cv_target_role_disabled",
                status=CheckStatus.FAIL,
                message="DraftCV includes visible target role while current policy disables it.",
                affected_section="header",
            )
        )
    return checks


def _draft_cv_section_checks(
    profile: ProfileData,
    plan: CVPlan,
    draft_cv: DraftCV,
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    if draft_cv.section_order != plan.section_order:
        checks.append(
            ValidationCheck(
                id="draft_cv_section_order_matches_plan",
                status=CheckStatus.FAIL,
                message="DraftCV section order does not match CVPlan.",
                affected_section="section_order",
            )
        )
    if draft_cv.section_order != profile.preferences.section_order:
        checks.append(
            ValidationCheck(
                id="draft_cv_section_order_matches_profile",
                status=CheckStatus.FAIL,
                message="DraftCV section order does not match ProfileData preferences.",
                affected_section="section_order",
            )
        )
    if not draft_cv.education:
        checks.append(
            ValidationCheck(
                id="draft_cv_has_education",
                status=CheckStatus.FAIL,
                message="DraftCV must include education.",
                affected_section="education",
            )
        )
    return checks


def _draft_cv_project_checks(
    profile: ProfileData,
    plan: CVPlan,
    draft_cv: DraftCV,
    draft_bullets: DraftBulletSet | None,
) -> list[ValidationCheck]:
    selected_ids = [project.project_id for project in plan.selected_projects]
    draft_ids = [project.project_id for project in draft_cv.projects]
    checks = _id_list_matches_check(
        actual=draft_ids,
        expected=selected_ids,
        check_id="draft_cv_projects_match_plan",
        message="DraftCV projects do not match CVPlan selected projects.",
        affected_section="projects",
    )
    profile_project_ids = {project.id for project in profile.projects}
    checks.extend(
        _all_ids_exist_checks(
            ids=draft_ids,
            valid_ids=profile_project_ids,
            check_id="draft_cv_project_exists",
            label="project",
            affected_section="projects",
        )
    )
    checks.extend(
        _draft_bullet_text_checks(
            section="projects",
            draft_items={project.project_id: project.bullets for project in draft_cv.projects},
            draft_bullets=draft_bullets,
        )
    )
    return checks


def _draft_cv_experience_checks(
    profile: ProfileData,
    plan: CVPlan,
    draft_cv: DraftCV,
    draft_bullets: DraftBulletSet | None,
) -> list[ValidationCheck]:
    selected_ids = [experience.experience_id for experience in plan.included_experience]
    draft_ids = [experience.experience_id for experience in draft_cv.experience]
    checks = _id_list_matches_check(
        actual=draft_ids,
        expected=selected_ids,
        check_id="draft_cv_experience_matches_plan",
        message="DraftCV experience items do not match CVPlan included experience.",
        affected_section="experience",
    )
    profile_experience_ids = {experience.id for experience in profile.experience}
    checks.extend(
        _all_ids_exist_checks(
            ids=draft_ids,
            valid_ids=profile_experience_ids,
            check_id="draft_cv_experience_exists",
            label="experience",
            affected_section="experience",
        )
    )
    checks.extend(
        _draft_bullet_text_checks(
            section="experience",
            draft_items={
                experience.experience_id: experience.bullets
                for experience in draft_cv.experience
            },
            draft_bullets=draft_bullets,
        )
    )
    return checks


def _draft_cv_skill_checks(
    profile: ProfileData,
    plan: CVPlan,
    draft_cv: DraftCV,
) -> list[ValidationCheck]:
    skill_by_id = {skill.id: skill for skill in profile.skills}
    expected_skill_names = [
        skill_by_id[item.skill_id].name
        for item in plan.included_skills
        if item.skill_id in skill_by_id
    ]
    actual_skill_names = [
        skill for group in draft_cv.skill_groups for skill in group.skills
    ]
    return _id_list_matches_check(
        actual=actual_skill_names,
        expected=expected_skill_names,
        check_id="draft_cv_skills_match_plan",
        message="DraftCV skills do not match CVPlan included skills.",
        affected_section="skills",
    )


def _id_list_matches_check(
    actual: list[str],
    expected: list[str],
    check_id: str,
    message: str,
    affected_section: str,
) -> list[ValidationCheck]:
    if actual == expected:
        return []
    return [
        ValidationCheck(
            id=check_id,
            status=CheckStatus.FAIL,
            message=f"{message} Expected {expected}, got {actual}.",
            affected_section=affected_section,
        )
    ]


def _all_ids_exist_checks(
    ids: list[str],
    valid_ids: set[str],
    check_id: str,
    label: str,
    affected_section: str,
) -> list[ValidationCheck]:
    return [
        ValidationCheck(
            id=check_id,
            status=CheckStatus.FAIL,
            message=f"DraftCV references unknown {label} id {item_id}.",
            affected_section=affected_section,
        )
        for item_id in ids
        if item_id not in valid_ids
    ]


def _draft_bullet_text_checks(
    section: str,
    draft_items: dict[str, list[str]],
    draft_bullets: DraftBulletSet | None,
) -> list[ValidationCheck]:
    if draft_bullets is None:
        return []

    expected_text_by_id: dict[str, list[str]] = {}
    for draft in draft_bullets.draft_bullets:
        if draft.target_section == section:
            expected_text_by_id.setdefault(draft.source_id, []).append(draft.text)

    checks: list[ValidationCheck] = []
    for source_id, expected_texts in expected_text_by_id.items():
        actual_bullets = draft_items.get(source_id, [])
        if actual_bullets != expected_texts:
            checks.append(
                ValidationCheck(
                    id="draft_cv_bullets_match_validated_drafts",
                    status=CheckStatus.FAIL,
                    message=(
                        f"DraftCV bullets for {source_id} do not match "
                        "validated DraftBullet text."
                    ),
                    affected_section=section,
                )
            )
    return checks
