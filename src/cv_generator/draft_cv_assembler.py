"""Deterministic assembly of renderer-ready draft CV content."""

from __future__ import annotations

from cv_generator.draft_bullet_validator import validate_draft_bullets
from cv_generator.schemas import (
    BulletPolicy,
    CVPlan,
    DraftBullet,
    DraftBulletSet,
    DraftCV,
    DraftCVEducationItem,
    DraftCVExperienceItem,
    DraftCVLanguageItem,
    DraftCVProjectItem,
    DraftCVSkillGroup,
    ProfileData,
)


class DraftCVAssemblyError(ValueError):
    """Raised when validated inputs cannot be assembled into a DraftCV."""


def assemble_draft_cv(
    profile: ProfileData,
    plan: CVPlan,
    draft_bullets: DraftBulletSet,
    bullet_policy: BulletPolicy | None = None,
) -> DraftCV:
    """Assemble DraftCV from validated profile, plan, and draft bullets."""
    bullet_report = validate_draft_bullets(profile, plan, draft_bullets, bullet_policy)
    if bullet_report.status != "pass":
        reasons = "; ".join(bullet_report.reasons)
        raise DraftCVAssemblyError(f"Draft bullets must pass validation before assembly: {reasons}")

    draft_by_spec = {
        (draft.target_section, draft.source_id, draft.bullet_id): draft
        for draft in draft_bullets.draft_bullets
    }

    return DraftCV(
        company=plan.company,
        role_title=plan.role_title,
        target_language=plan.target_language,
        template_style=plan.template_style,
        section_order=plan.section_order,
        include_summary=plan.include_summary,
        include_target_role=plan.include_target_role,
        skills_layout=profile.preferences.skills_layout,
        candidate=profile.candidate,
        education=_assemble_education(profile),
        projects=_assemble_projects(profile, plan, draft_by_spec),
        experience=_assemble_experience(profile, plan, draft_by_spec),
        skill_groups=_assemble_skill_groups(profile, plan),
        languages=_assemble_languages(profile),
        bold_keywords=plan.bold_keywords,
        source_plan_warnings=plan.warnings,
    )


def _assemble_education(profile: ProfileData) -> list[DraftCVEducationItem]:
    return [
        DraftCVEducationItem(
            education_id=item.id,
            institution=item.institution,
            program=item.program,
            location=item.location,
            start_date=item.start_date,
            expected_end_date=item.expected_end_date,
            status=item.status,
            display_date=item.display_date,
            evidence_refs=item.evidence_refs,
        )
        for item in profile.education
    ]


def _assemble_projects(
    profile: ProfileData,
    plan: CVPlan,
    draft_by_spec: dict[tuple[str, str, str], DraftBullet],
) -> list[DraftCVProjectItem]:
    project_by_id = {project.id: project for project in profile.projects}
    projects: list[DraftCVProjectItem] = []

    for selected in plan.selected_projects:
        project = project_by_id.get(selected.project_id)
        if project is None:
            raise DraftCVAssemblyError(
                f"Selected project {selected.project_id} is not defined in ProfileData."
            )

        projects.append(
            DraftCVProjectItem(
                project_id=project.id,
                name=project.name,
                context=project.context,
                team_context=project.team_context,
                display_title=selected.display_title or project.display_title,
                display_context=selected.display_context or project.display_context,
                display_tools=selected.display_tools or project.display_tools,
                bullets=_draft_texts_for_source("projects", project.id, plan, draft_by_spec),
                evidence_refs=project.evidence_refs,
            )
        )
    return projects


def _assemble_experience(
    profile: ProfileData,
    plan: CVPlan,
    draft_by_spec: dict[tuple[str, str, str], DraftBullet],
) -> list[DraftCVExperienceItem]:
    experience_by_id = {experience.id: experience for experience in profile.experience}
    items: list[DraftCVExperienceItem] = []

    for selected in plan.included_experience:
        experience = experience_by_id.get(selected.experience_id)
        if experience is None:
            raise DraftCVAssemblyError(
                f"Selected experience {selected.experience_id} is not defined in ProfileData."
            )

        items.append(
            DraftCVExperienceItem(
                experience_id=experience.id,
                organization=experience.organization,
                role=experience.role,
                location=experience.location,
                start_date=experience.start_date,
                end_date=experience.end_date,
                display_organization=experience.display_organization,
                display_location=experience.display_location,
                display_date=experience.display_date,
                depth=selected.depth,
                bullets=_draft_texts_for_source(
                    "experience", experience.id, plan, draft_by_spec
                ),
                evidence_refs=experience.evidence_refs,
            )
        )
    return items


def _assemble_skill_groups(profile: ProfileData, plan: CVPlan) -> list[DraftCVSkillGroup]:
    skill_by_id = {skill.id: skill for skill in profile.skills}
    grouped: dict[str, list[str]] = {}

    for item in plan.included_skills:
        skill = skill_by_id.get(item.skill_id)
        if skill is None:
            raise DraftCVAssemblyError(
                f"Included skill {item.skill_id} is not defined in ProfileData."
            )
        grouped.setdefault(skill.category, []).append(skill.name)

    return [
        DraftCVSkillGroup(category=category, skills=skills)
        for category, skills in grouped.items()
    ]


def _assemble_languages(profile: ProfileData) -> list[DraftCVLanguageItem]:
    return [
        DraftCVLanguageItem(name=language.name, level=language.level)
        for language in profile.languages
    ]


def _draft_texts_for_source(
    section: str,
    source_id: str,
    plan: CVPlan,
    draft_by_spec: dict[tuple[str, str, str], DraftBullet],
) -> list[str]:
    """Return validated draft texts in the same order as CVPlan bullet specs."""
    texts: list[str] = []
    for spec in plan.bullet_specs:
        if spec.target_section != section or spec.source_id != source_id:
            continue
        draft = draft_by_spec.get((section, source_id, spec.bullet_id))
        if draft is not None:
            texts.append(draft.text)
    return texts
