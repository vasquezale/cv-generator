"""Policy-driven validators for profile data and CV plans."""

from __future__ import annotations

from collections.abc import Callable

from cv_generator.schemas import (
    BulletPolicy,
    BulletSpec,
    CVPlan,
    CheckStatus,
    JDAnalysis,
    ProfileData,
    Project,
    ValidationCheck,
    ValidationReport,
)
from cv_generator.validation_reports import report_from_checks

ProfileValidator = Callable[[ProfileData], list[ValidationCheck]]
PlanValidator = Callable[[CVPlan, ProfileData], list[ValidationCheck]]
JDAnalysisValidator = Callable[[JDAnalysis], list[ValidationCheck]]


def validate_profile(profile: ProfileData) -> ValidationReport:
    """Validate candidate profile data before it can be used for CV planning."""
    checks = _run_profile_validators(profile)
    return report_from_checks(checks)


def validate_cv_plan(
    plan: CVPlan,
    profile: ProfileData,
    bullet_policy: BulletPolicy | None = None,
) -> ValidationReport:
    """Validate a CV plan against the active candidate profile policy and evidence."""
    checks = _run_plan_validators(plan, profile)
    checks.extend(_bullet_spec_checks(plan, profile, bullet_policy or BulletPolicy()))
    return report_from_checks(checks)


def validate_jd_analysis(analysis: JDAnalysis) -> ValidationReport:
    """Validate job-description analysis before it can drive CV planning."""
    checks = _run_jd_analysis_validators(analysis)
    return report_from_checks(checks)


def _run_profile_validators(profile: ProfileData) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    for validator in PROFILE_VALIDATORS:
        checks.extend(validator(profile))
    return checks


def _run_plan_validators(plan: CVPlan, profile: ProfileData) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    for validator in PLAN_VALIDATORS:
        checks.extend(validator(plan, profile))
    return checks


def _run_jd_analysis_validators(analysis: JDAnalysis) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    for validator in JD_ANALYSIS_VALIDATORS:
        checks.extend(validator(analysis))
    return checks


def _profile_section_order_checks(profile: ProfileData) -> list[ValidationCheck]:
    return [_section_order_defined_check(profile.preferences.section_order)]


def _profile_summary_checks(profile: ProfileData) -> list[ValidationCheck]:
    return [_summary_disabled_check(profile.preferences.include_summary_by_default)]


def _profile_target_role_checks(profile: ProfileData) -> list[ValidationCheck]:
    return [_target_role_disabled_check(profile.preferences.include_target_role_by_default)]


def _plan_section_order_checks(plan: CVPlan, profile: ProfileData) -> list[ValidationCheck]:
    return [
        _section_order_matches_profile_policy_check(
            actual=plan.section_order,
            expected=profile.preferences.section_order,
        )
    ]


def _plan_summary_checks(plan: CVPlan, _profile: ProfileData) -> list[ValidationCheck]:
    return [_summary_disabled_check(plan.include_summary)]


def _plan_target_role_checks(plan: CVPlan, _profile: ProfileData) -> list[ValidationCheck]:
    return [_target_role_disabled_check(plan.include_target_role)]


def _plan_approval_checks(plan: CVPlan, _profile: ProfileData) -> list[ValidationCheck]:
    if not plan.human_review_required:
        return []

    if plan.approval is None:
        return [
            ValidationCheck(
                id="plan_human_review_has_approval_artifact",
                status=CheckStatus.WARNING,
                message=(
                    "CVPlan requires human review but has no durable approval artifact."
                ),
                affected_section="approval",
            )
        ]

    if plan.approval.decision != "approved":
        return [
            ValidationCheck(
                id="plan_human_review_approved",
                status=CheckStatus.FAIL,
                message=(
                    "CVPlan has a human review artifact, but the decision is not approved."
                ),
                affected_section="approval",
            )
        ]

    return [
        ValidationCheck(
            id="plan_human_review_approved",
            status=CheckStatus.PASS,
            message="CVPlan human review is durably approved.",
            affected_section="approval",
        )
    ]


def _plan_skill_checks(plan: CVPlan, profile: ProfileData) -> list[ValidationCheck]:
    return _skill_plan_checks(plan, profile)


def _jd_source_checks(analysis: JDAnalysis) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    if not analysis.source.extracted_text.strip():
        checks.append(
            ValidationCheck(
                id="jd_source_has_text",
                status=CheckStatus.FAIL,
                message="JD source has no extractable text.",
                affected_section="source",
            )
        )
    else:
        checks.append(
            ValidationCheck(
                id="jd_source_has_text",
                status=CheckStatus.PASS,
                message="JD source includes extractable text.",
                affected_section="source",
            )
        )

    if analysis.source.extraction_warnings:
        checks.append(
            ValidationCheck(
                id="jd_source_warnings_require_review",
                status=CheckStatus.WARNING,
                message="JD source has extraction warnings and requires human review.",
                affected_section="source",
            )
        )
    return checks


def _jd_requirement_span_checks(analysis: JDAnalysis) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    for field_name, items in _requirement_items_requiring_spans(analysis).items():
        checks.extend(_source_span_checks_for_items(analysis, field_name, items))
    return checks


def _jd_source_quote_checks(analysis: JDAnalysis) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    source_text = analysis.source.extracted_text.lower()
    for span in analysis.source_spans:
        if span.inference:
            checks.append(
                ValidationCheck(
                    id="jd_source_span_inference_requires_review",
                    status=CheckStatus.WARNING,
                    message=f"Source span for {span.field} is marked as inference.",
                    affected_section="source_spans",
                )
            )
            continue

        if span.quote.lower() not in source_text:
            checks.append(
                ValidationCheck(
                    id="jd_source_quote_in_text",
                    status=CheckStatus.FAIL,
                    message=f"Source quote for {span.field} was not found in JD source text.",
                    affected_section="source_spans",
                )
            )
    return checks


def _jd_classification_checks(analysis: JDAnalysis) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    if analysis.classification.confidence < 0.6:
        checks.append(
            ValidationCheck(
                id="jd_classification_confidence",
                status=CheckStatus.WARNING,
                message="JD classification confidence is below 0.60 and requires review.",
                affected_section="classification",
            )
        )

    if analysis.classification.seniority == "unknown":
        checks.append(
            ValidationCheck(
                id="jd_seniority_known",
                status=CheckStatus.WARNING,
                message="JD seniority is unknown and requires human confirmation.",
                affected_section="classification",
            )
        )
    return checks


def _jd_location_constraint_checks(analysis: JDAnalysis) -> list[ValidationCheck]:
    if analysis.job.modality != "remote" or not analysis.requirements.location_constraints:
        return []

    return [
        ValidationCheck(
            id="jd_remote_role_has_location_constraints",
            status=CheckStatus.WARNING,
            message="JD is marked remote but also includes location constraints.",
            affected_section="requirements.location_constraints",
        )
    ]


def _project_evidence_checks(profile: ProfileData) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    for project in profile.projects:
        if not project.evidence_refs:
            checks.append(
                ValidationCheck(
                    id="project_evidence_refs",
                    status=CheckStatus.FAIL,
                    message=f"Project {project.id} has no evidence references.",
                    affected_section="projects",
                )
            )
    return checks


def _skill_plan_checks(plan: CVPlan, profile: ProfileData) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    profile_skills = {skill.id: skill for skill in profile.skills}
    blocked_names = {skill.skill_name.lower() for skill in plan.blocked_skills}

    for item in plan.included_skills:
        skill = profile_skills.get(item.skill_id)
        if skill is None:
            checks.append(
                ValidationCheck(
                    id="included_skill_exists",
                    status=CheckStatus.FAIL,
                    message=f"Skill {item.skill_id} is not defined in ProfileData.",
                    affected_section="skills",
                )
            )
            continue

        if skill.name.lower() in blocked_names:
            checks.append(
                ValidationCheck(
                    id="blocked_skill_not_included",
                    status=CheckStatus.FAIL,
                    message=f"Blocked skill {skill.name} is included in the plan.",
                    affected_section="skills",
                )
            )

        if not item.evidence_refs and not skill.evidence_refs:
            checks.append(
                ValidationCheck(
                    id="included_skill_has_evidence",
                    status=CheckStatus.FAIL,
                    message=f"Skill {skill.name} has no evidence references.",
                    affected_section="skills",
                )
            )
    return checks


def _requirement_items_requiring_spans(analysis: JDAnalysis) -> dict[str, list[str]]:
    return {
        "requirements.must_have_skills": analysis.requirements.must_have_skills,
        "requirements.nice_to_have_skills": analysis.requirements.nice_to_have_skills,
        "requirements.responsibilities": analysis.requirements.responsibilities,
        "requirements.tools_explicitly_mentioned": (
            analysis.requirements.tools_explicitly_mentioned
        ),
        "requirements.education_requirements": analysis.requirements.education_requirements,
        "requirements.language_requirements": analysis.requirements.language_requirements,
        "requirements.location_constraints": analysis.requirements.location_constraints,
    }


def _source_span_checks_for_items(
    analysis: JDAnalysis,
    field_name: str,
    items: list[str],
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    span_items = {
        span.item.lower()
        for span in analysis.source_spans
        if span.field == field_name and span.item is not None
    }
    field_has_span = any(span.field == field_name for span in analysis.source_spans)

    for item in items:
        if item.lower() in span_items:
            continue
        if len(items) == 1 and field_has_span:
            continue

        checks.append(
            ValidationCheck(
                id="jd_requirement_has_source_span",
                status=CheckStatus.FAIL,
                message=f"JD item '{item}' in {field_name} has no matching source span.",
                affected_section=field_name,
            )
        )

    if items and field_has_span:
        checks.append(
            ValidationCheck(
                id="jd_requirement_has_source_span",
                status=CheckStatus.PASS,
                message=f"{field_name} has source evidence.",
                affected_section=field_name,
            )
        )
    return checks


def _bullet_spec_checks(
    plan: CVPlan,
    profile: ProfileData,
    bullet_policy: BulletPolicy,
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    project_by_id = {project.id: project for project in profile.projects}
    for bullet in plan.bullet_specs:
        if bullet.inflation_risk in {"medium", "high"}:
            checks.append(
                ValidationCheck(
                    id="inflation_risk_requires_review",
                    status=CheckStatus.WARNING,
                    message=(
                        f"Bullet for {bullet.source_id} has {bullet.inflation_risk} "
                        "inflation risk and requires human review."
                    ),
                    affected_section=bullet.target_section,
                )
            )

        if not bullet.evidence_refs:
            checks.append(
                ValidationCheck(
                    id="bullet_has_evidence",
                    status=CheckStatus.FAIL,
                    message=f"Bullet for {bullet.source_id} has no evidence references.",
                    affected_section=bullet.target_section,
                )
            )

        checks.extend(_bullet_required_field_checks(bullet, bullet_policy))
        checks.extend(_bullet_action_policy_checks(bullet, bullet_policy))
        checks.extend(_bullet_project_claim_checks(bullet, project_by_id))
        checks.extend(_bullet_missing_recommended_field_checks(bullet, bullet_policy))
    return checks


def _bullet_required_field_checks(
    bullet: BulletSpec,
    bullet_policy: BulletPolicy,
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    for field_name in bullet_policy.required_spec_fields:
        value = getattr(bullet, field_name, None)
        if _is_empty_policy_value(value):
            checks.append(
                ValidationCheck(
                    id="bullet_required_field_present",
                    status=CheckStatus.FAIL,
                    message=f"Bullet for {bullet.source_id} is missing required {field_name}.",
                    affected_section=bullet.target_section,
                )
            )
    return checks


def _bullet_action_policy_checks(
    bullet: BulletSpec,
    bullet_policy: BulletPolicy,
) -> list[ValidationCheck]:
    normalized_action = _normalize_policy_text(bullet.action)
    forbidden_verbs = {
        _normalize_policy_text(verb) for verb in bullet_policy.forbidden_weak_verbs
    }
    preferred_verbs = {
        _normalize_policy_text(verb) for verb in bullet_policy.preferred_action_verbs
    }

    if normalized_action in forbidden_verbs:
        return [
            ValidationCheck(
                id="bullet_action_is_specific",
                status=CheckStatus.FAIL,
                message=f"Bullet for {bullet.source_id} uses weak action verb '{bullet.action}'.",
                affected_section=bullet.target_section,
            )
        ]

    if preferred_verbs and normalized_action not in preferred_verbs:
        return [
            ValidationCheck(
                id="bullet_action_is_preferred",
                status=CheckStatus.WARNING,
                message=(
                    f"Bullet for {bullet.source_id} uses action '{bullet.action}', "
                    "which is not in the preferred action verb list."
                ),
                affected_section=bullet.target_section,
            )
        ]

    return []


def _bullet_project_claim_checks(
    bullet: BulletSpec,
    project_by_id: dict[str, Project],
) -> list[ValidationCheck]:
    if bullet.target_section != "projects":
        return []

    project = project_by_id.get(bullet.source_id)
    if project is None:
        return [
            ValidationCheck(
                id="bullet_project_exists",
                status=CheckStatus.FAIL,
                message=f"Bullet source project {bullet.source_id} does not exist in ProfileData.",
                affected_section="projects",
            )
        ]

    checks: list[ValidationCheck] = []
    allowed_claims = {_normalize_policy_text(claim) for claim in project.allowed_claims}
    for claim in bullet.source_claims:
        if _normalize_policy_text(claim) not in allowed_claims:
            checks.append(
                ValidationCheck(
                    id="bullet_uses_allowed_claim",
                    status=CheckStatus.FAIL,
                    message=f"Bullet for {bullet.source_id} uses a claim not allowed by profile.",
                    affected_section=bullet.target_section,
                )
            )

    bullet_text = _bullet_spec_text_for_policy(bullet)
    for forbidden_claim in project.forbidden_claims:
        if _normalize_policy_text(forbidden_claim) in bullet_text:
            checks.append(
                ValidationCheck(
                    id="bullet_respects_forbidden_claims",
                    status=CheckStatus.FAIL,
                    message=f"Bullet for {bullet.source_id} references a forbidden claim.",
                    affected_section=bullet.target_section,
                )
            )
    return checks


def _bullet_missing_recommended_field_checks(
    bullet: BulletSpec,
    bullet_policy: BulletPolicy,
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    for field_name in bullet_policy.warning_when_missing:
        value = getattr(bullet, field_name, None)
        if _is_empty_policy_value(value):
            checks.append(
                ValidationCheck(
                    id="bullet_recommended_field_present",
                    status=CheckStatus.WARNING,
                    message=(
                        f"Bullet for {bullet.source_id} has no {field_name}; "
                        "human review should confirm whether evidence exists."
                    ),
                    affected_section=bullet.target_section,
                )
            )
    return checks


def _is_empty_policy_value(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, list):
        return not value
    return False


def _bullet_spec_text_for_policy(bullet: BulletSpec) -> str:
    parts = [
        bullet.action,
        bullet.recruiter_value,
        bullet.technical_detail,
        bullet.validation_or_result or "",
        bullet.recruiter_context,
        bullet.technical_context,
        *bullet.source_claims,
    ]
    return _normalize_policy_text(" ".join(parts))


def _normalize_policy_text(value: str) -> str:
    return " ".join(value.lower().split())


def _section_order_defined_check(section_order: list[str]) -> ValidationCheck:
    if not section_order:
        return ValidationCheck(
            id="section_order_defined",
            status=CheckStatus.FAIL,
            message="Profile section order must not be empty.",
            affected_section="section_order",
        )
    return ValidationCheck(
        id="section_order_defined",
        status=CheckStatus.PASS,
        message="Profile section order is defined.",
        affected_section="section_order",
    )


def _section_order_matches_profile_policy_check(
    actual: list[str],
    expected: list[str],
) -> ValidationCheck:
    if actual != expected:
        return ValidationCheck(
            id="section_order_matches_profile_policy",
            status=CheckStatus.FAIL,
            message=(
                "CV plan section order does not match the active profile policy. "
                f"Expected {expected}, got {actual}."
            ),
            affected_section="section_order",
        )
    return ValidationCheck(
        id="section_order_matches_profile_policy",
        status=CheckStatus.PASS,
        message="CV plan section order matches the active profile policy.",
        affected_section="section_order",
    )


def _summary_disabled_check(include_summary: bool) -> ValidationCheck:
    if include_summary:
        return ValidationCheck(
            id="summary_disabled_by_default",
            status=CheckStatus.FAIL,
            message="Summary is enabled, but the default policy disables generic summaries.",
            affected_section="summary",
        )
    return ValidationCheck(
        id="summary_disabled_by_default",
        status=CheckStatus.PASS,
        message="Summary is disabled.",
        affected_section="summary",
    )


def _target_role_disabled_check(include_target_role: bool) -> ValidationCheck:
    if include_target_role:
        return ValidationCheck(
            id="target_role_disabled_by_default",
            status=CheckStatus.FAIL,
            message="Visible target role is enabled, but default policy disables it.",
            affected_section="header",
        )
    return ValidationCheck(
        id="target_role_disabled_by_default",
        status=CheckStatus.PASS,
        message="Visible target role is disabled.",
        affected_section="header",
    )


PROFILE_VALIDATORS: tuple[ProfileValidator, ...] = (
    _profile_section_order_checks,
    _profile_summary_checks,
    _profile_target_role_checks,
    _project_evidence_checks,
)

PLAN_VALIDATORS: tuple[PlanValidator, ...] = (
    _plan_section_order_checks,
    _plan_summary_checks,
    _plan_target_role_checks,
    _plan_approval_checks,
    _plan_skill_checks,
)

JD_ANALYSIS_VALIDATORS: tuple[JDAnalysisValidator, ...] = (
    _jd_source_checks,
    _jd_requirement_span_checks,
    _jd_source_quote_checks,
    _jd_classification_checks,
    _jd_location_constraint_checks,
)
