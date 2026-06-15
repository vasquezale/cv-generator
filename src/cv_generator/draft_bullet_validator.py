"""Validation for drafted CV bullets produced after CV planning."""

from __future__ import annotations

import re

from cv_generator.schemas import (
    BulletPolicy,
    BulletSpec,
    CVPlan,
    CheckStatus,
    DraftBullet,
    DraftBulletSet,
    ProfileData,
    Project,
    Skill,
    ValidationCheck,
    ValidationReport,
)
from cv_generator.text_normalization import contains_skill_term, normalize_skill_key
from cv_generator.validation_reports import report_from_checks

_FIRST_PERSON_PATTERN = re.compile(
    r"\b(i|my|me|we|our|us|yo|mi|mis|nosotros|nosotras|nuestro|nuestra)\b",
    flags=re.IGNORECASE,
)
_FIRST_ACTION_PATTERN = re.compile(r"^\W*([\wÁÉÍÓÚÜÑáéíóúüñ]+)", flags=re.UNICODE)


def validate_draft_bullets(
    profile: ProfileData,
    plan: CVPlan,
    draft_bullets: DraftBulletSet,
    bullet_policy: BulletPolicy | None = None,
) -> ValidationReport:
    """Validate drafted bullets against the approved CV plan and evidence."""
    policy = bullet_policy or BulletPolicy()
    checks = _draft_bullet_coverage_checks(plan, draft_bullets)
    checks.extend(_draft_bullet_content_checks(profile, plan, draft_bullets, policy))
    return report_from_checks(checks)


def _draft_bullet_coverage_checks(
    plan: CVPlan,
    draft_bullets: DraftBulletSet,
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    expected_keys = {
        (spec.target_section, spec.source_id, spec.bullet_id) for spec in plan.bullet_specs
    }
    seen_keys: dict[tuple[str, str, str], int] = {}

    if not draft_bullets.draft_bullets:
        return [
            ValidationCheck(
                id="draft_bullets_present",
                status=CheckStatus.FAIL,
                message="DraftBulletSet must include at least one draft bullet.",
                affected_section="draft_bullets",
            )
        ]

    for draft in draft_bullets.draft_bullets:
        key = (draft.target_section, draft.source_id, draft.bullet_id)
        seen_keys[key] = seen_keys.get(key, 0) + 1
        if key not in expected_keys:
            checks.append(
                ValidationCheck(
                    id="draft_bullet_matches_plan",
                    status=CheckStatus.FAIL,
                    message=(
                        f"Draft bullet for {draft.source_id} in {draft.target_section} "
                        "does not match any CVPlan bullet spec."
                    ),
                    affected_section=draft.target_section,
                )
            )

    for key, count in seen_keys.items():
        if count > 1:
            checks.append(
                ValidationCheck(
                    id="draft_bullet_unique_per_spec",
                    status=CheckStatus.FAIL,
                    message=(
                        f"Draft bullet {key[2]} for {key[1]} in {key[0]} is duplicated."
                    ),
                    affected_section=key[0],
                )
            )

    for key in sorted(expected_keys - set(seen_keys)):
        checks.append(
            ValidationCheck(
                id="draft_bullet_covers_plan_spec",
                status=CheckStatus.FAIL,
                message=(
                    f"CVPlan bullet spec {key[2]} for {key[1]} in {key[0]} "
                    "has no draft bullet."
                ),
                affected_section=key[0],
            )
        )
    return checks


def _draft_bullet_content_checks(
    profile: ProfileData,
    plan: CVPlan,
    draft_bullets: DraftBulletSet,
    bullet_policy: BulletPolicy,
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    spec_by_key = {
        (spec.target_section, spec.source_id, spec.bullet_id): spec
        for spec in plan.bullet_specs
    }
    project_by_id = {project.id: project for project in profile.projects}
    skill_by_id = {skill.id: skill for skill in profile.skills}

    for draft in draft_bullets.draft_bullets:
        spec = spec_by_key.get((draft.target_section, draft.source_id, draft.bullet_id))
        if spec is None:
            continue

        checks.extend(_draft_evidence_checks(draft, spec))
        checks.extend(_draft_claim_checks(draft, spec, project_by_id))
        checks.extend(_draft_tool_checks(draft, profile, plan, spec, skill_by_id))
        checks.extend(_draft_text_policy_checks(draft, profile, plan, spec, bullet_policy))
        checks.extend(_draft_review_checks(draft, plan))
    return checks


def _draft_evidence_checks(draft: DraftBullet, spec: BulletSpec) -> list[ValidationCheck]:
    if not draft.evidence_refs:
        return [
            ValidationCheck(
                id="draft_bullet_has_evidence",
                status=CheckStatus.FAIL,
                message=f"Draft bullet for {draft.source_id} has no evidence references.",
                affected_section=draft.target_section,
            )
        ]

    spec_evidence = set(spec.evidence_refs)
    unsupported_refs = [ref for ref in draft.evidence_refs if ref not in spec_evidence]
    if unsupported_refs:
        return [
            ValidationCheck(
                id="draft_bullet_evidence_matches_plan",
                status=CheckStatus.FAIL,
                message=(
                    f"Draft bullet for {draft.source_id} uses evidence not present "
                    f"in its CVPlan spec: {unsupported_refs}."
                ),
                affected_section=draft.target_section,
            )
        ]
    return []


def _draft_claim_checks(
    draft: DraftBullet,
    spec: BulletSpec,
    project_by_id: dict[str, Project],
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    allowed_claims = {_normalize_policy_text(claim) for claim in spec.source_claims}
    for claim in draft.used_claims:
        if _normalize_policy_text(claim) not in allowed_claims:
            checks.append(
                ValidationCheck(
                    id="draft_bullet_claim_matches_spec",
                    status=CheckStatus.FAIL,
                    message=f"Draft bullet for {draft.source_id} uses a claim outside its spec.",
                    affected_section=draft.target_section,
                )
            )

    if draft.target_section == "projects":
        project = project_by_id.get(draft.source_id)
        if project is not None:
            checks.extend(_draft_forbidden_project_claim_checks(draft, project))
    return checks


def _draft_forbidden_project_claim_checks(
    draft: DraftBullet,
    project: Project,
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    draft_text = _normalize_policy_text(draft.text)
    for forbidden_claim in project.forbidden_claims:
        if _normalize_policy_text(forbidden_claim) in draft_text:
            checks.append(
                ValidationCheck(
                    id="draft_bullet_respects_forbidden_claims",
                    status=CheckStatus.FAIL,
                    message=f"Draft bullet for {draft.source_id} references a forbidden claim.",
                    affected_section=draft.target_section,
                )
            )
    return checks


def _draft_tool_checks(
    draft: DraftBullet,
    profile: ProfileData,
    plan: CVPlan,
    spec: BulletSpec,
    skill_by_id: dict[str, Skill],
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    allowed_tools = _allowed_draft_tool_keys(plan, spec, skill_by_id)
    for tool in draft.used_tools:
        if normalize_skill_key(tool) not in allowed_tools:
            checks.append(
                ValidationCheck(
                    id="draft_bullet_tool_allowed_by_plan",
                    status=CheckStatus.FAIL,
                    message=f"Draft bullet for {draft.source_id} uses unsupported tool '{tool}'.",
                    affected_section=draft.target_section,
                )
            )

    checks.extend(_draft_blocked_skill_text_checks(draft, plan))
    checks.extend(_draft_disallowed_project_tool_text_checks(draft, profile, plan, spec))
    return checks


def _allowed_draft_tool_keys(
    plan: CVPlan,
    spec: BulletSpec,
    skill_by_id: dict[str, Skill],
) -> set[str]:
    allowed: set[str] = set()
    for item in plan.included_skills:
        allowed.add(normalize_skill_key(item.skill_id))
        skill = skill_by_id.get(item.skill_id)
        if skill is not None:
            allowed.add(normalize_skill_key(skill.name))

    for tool in spec.tools_or_methods:
        allowed.add(normalize_skill_key(tool))
    return allowed


def _draft_blocked_skill_text_checks(
    draft: DraftBullet,
    plan: CVPlan,
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    for blocked_skill in plan.blocked_skills:
        if contains_skill_term(draft.text, blocked_skill.skill_name):
            checks.append(
                ValidationCheck(
                    id="draft_bullet_avoids_blocked_skills",
                    status=CheckStatus.FAIL,
                    message=(
                        f"Draft bullet for {draft.source_id} mentions blocked skill "
                        f"'{blocked_skill.skill_name}'."
                    ),
                    affected_section=draft.target_section,
                )
            )
    return checks


def _draft_disallowed_project_tool_text_checks(
    draft: DraftBullet,
    profile: ProfileData,
    plan: CVPlan,
    spec: BulletSpec,
) -> list[ValidationCheck]:
    project = next(
        (candidate for candidate in profile.projects if candidate.id == draft.source_id),
        None,
    )
    if project is None:
        return []

    skill_by_id = {skill.id: skill for skill in profile.skills}
    allowed_tools = _allowed_draft_tool_keys(plan, spec, skill_by_id)
    checks: list[ValidationCheck] = []
    for skill in project.skills_used:
        if normalize_skill_key(skill) in allowed_tools:
            continue
        if contains_skill_term(draft.text, skill):
            checks.append(
                ValidationCheck(
                    id="draft_bullet_avoids_disallowed_project_tools",
                    status=CheckStatus.FAIL,
                    message=(
                        f"Draft bullet for {draft.source_id} mentions project tool "
                        f"'{skill}' outside the allowed plan tools."
                    ),
                    affected_section=draft.target_section,
                )
            )
    return checks


def _draft_text_policy_checks(
    draft: DraftBullet,
    profile: ProfileData,
    plan: CVPlan,
    spec: BulletSpec,
    bullet_policy: BulletPolicy,
) -> list[ValidationCheck]:
    checks = _draft_first_action_checks(draft, bullet_policy)
    checks.extend(_draft_first_person_checks(draft))
    checks.extend(_draft_language_checks(draft, plan))
    checks.extend(_draft_profile_text_support_checks(draft, profile, spec))
    return checks


def _draft_first_action_checks(
    draft: DraftBullet,
    bullet_policy: BulletPolicy,
) -> list[ValidationCheck]:
    match = _FIRST_ACTION_PATTERN.search(draft.text.strip())
    if match is None:
        return [
            ValidationCheck(
                id="draft_bullet_starts_with_action",
                status=CheckStatus.FAIL,
                message=f"Draft bullet for {draft.source_id} does not start with an action verb.",
                affected_section=draft.target_section,
            )
        ]

    first_action = _normalize_policy_text(match.group(1))
    forbidden_verbs = {
        _normalize_policy_text(verb) for verb in bullet_policy.forbidden_weak_verbs
    }
    if first_action in forbidden_verbs:
        return [
            ValidationCheck(
                id="draft_bullet_action_is_specific",
                status=CheckStatus.FAIL,
                message=(
                    f"Draft bullet for {draft.source_id} starts with weak action "
                    f"verb '{match.group(1)}'."
                ),
                affected_section=draft.target_section,
            )
        ]
    return []


def _draft_first_person_checks(draft: DraftBullet) -> list[ValidationCheck]:
    if _FIRST_PERSON_PATTERN.search(draft.text) is None:
        return []
    return [
        ValidationCheck(
            id="draft_bullet_avoids_first_person",
            status=CheckStatus.FAIL,
            message=f"Draft bullet for {draft.source_id} uses first-person wording.",
            affected_section=draft.target_section,
        )
    ]


def _draft_language_checks(draft: DraftBullet, plan: CVPlan) -> list[ValidationCheck]:
    if draft.language is None or draft.language == plan.target_language:
        return []
    return [
        ValidationCheck(
            id="draft_bullet_language_matches_plan",
            status=CheckStatus.WARNING,
            message=(
                f"Draft bullet for {draft.source_id} is marked as {draft.language}, "
                f"but the CVPlan target language is {plan.target_language}."
            ),
            affected_section=draft.target_section,
        )
    ]


def _draft_profile_text_support_checks(
    draft: DraftBullet,
    profile: ProfileData,
    spec: BulletSpec,
) -> list[ValidationCheck]:
    if draft.used_claims or not spec.source_claims:
        return []

    project = next(
        (candidate for candidate in profile.projects if candidate.id == draft.source_id),
        None,
    )
    if project is None:
        return []

    if draft.target_section == "projects":
        return [
            ValidationCheck(
                id="draft_bullet_declares_used_claims",
                status=CheckStatus.FAIL,
                message=(
                    f"Draft bullet for {draft.source_id} must declare which source claim "
                    "supports the final wording."
                ),
                affected_section=draft.target_section,
            )
        ]

    return [
        ValidationCheck(
            id="draft_bullet_declares_used_claims",
            status=CheckStatus.WARNING,
            message=(
                f"Draft bullet for {draft.source_id} should declare which source claim "
                "supports the final wording."
            ),
            affected_section=draft.target_section,
        )
    ]


def _draft_review_checks(draft: DraftBullet, plan: CVPlan) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    if draft.needs_review:
        checks.append(
            ValidationCheck(
                id="draft_bullet_needs_review",
                status=CheckStatus.WARNING,
                message=f"Draft bullet for {draft.source_id} was marked for human review.",
                affected_section=draft.target_section,
            )
        )

    if plan.human_review_required:
        checks.append(
            ValidationCheck(
                id="draft_bullet_plan_review_noted",
                status=CheckStatus.WARNING,
                message="CVPlan still carries human_review_required=true.",
                affected_section=draft.target_section,
            )
        )
    return checks


def _normalize_policy_text(value: str) -> str:
    return " ".join(value.lower().split())
