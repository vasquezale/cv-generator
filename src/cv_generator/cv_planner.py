"""Deterministic CV plan proposal from profile data and JD analysis."""

from __future__ import annotations

from dataclasses import dataclass

from cv_generator.schemas import (
    AlignmentAliases,
    BlockedSkill,
    BulletSpec,
    CVPlan,
    DisplayPolicy,
    ExperienceSelection,
    JDAnalysis,
    OmittedProject,
    ProfileData,
    Project,
    SelectedProject,
    Skill,
    SkillPlanItem,
)
from cv_generator.text_normalization import normalize_skill_key


@dataclass(frozen=True)
class SkillMatch:
    """Profile skill matched against a JD requirement."""

    requested_name: str
    skill: Skill | None
    matched_via_alias: str | None = None


@dataclass
class SkillSelectionState:
    """Mutable state used while selecting skills for a proposed CV plan."""

    skill_index: dict[str, Skill]
    selected_items: dict[str, SkillPlanItem]
    blocked: dict[str, BlockedSkill]
    alias_warnings: set[str]
    aliases: AlignmentAliases


def propose_cv_plan(
    profile: ProfileData,
    jd_analysis: JDAnalysis,
    aliases: AlignmentAliases | None = None,
) -> CVPlan:
    """Build a deterministic, conservative CVPlan proposal."""
    alignment_aliases = aliases or AlignmentAliases()
    selected_track = jd_analysis.classification.suggested_track
    selected_projects, omitted_projects = select_projects(profile, jd_analysis, alignment_aliases)
    included_experience = select_experience(profile, selected_track)
    included_skills, blocked_skills, alias_warnings = select_skills(
        profile,
        jd_analysis,
        selected_projects,
        alignment_aliases,
    )
    bullet_specs = create_bullet_specs(jd_analysis, selected_projects, included_experience, profile)
    warnings = collect_warnings(
        jd_analysis,
        blocked_skills,
        selected_projects,
        alias_warnings,
    )

    return CVPlan(
        company=jd_analysis.job.company,
        role_title=jd_analysis.job.role_title,
        selected_track=selected_track,
        target_language=profile.preferences.default_language,
        template_style=profile.preferences.template_style,
        section_order=profile.preferences.section_order,
        include_summary=profile.preferences.include_summary_by_default,
        include_target_role=profile.preferences.include_target_role_by_default,
        selected_projects=selected_projects,
        omitted_projects=omitted_projects,
        included_experience=included_experience,
        included_skills=included_skills,
        blocked_skills=blocked_skills,
        bullet_specs=bullet_specs,
        human_review_required=bool(blocked_skills or warnings),
        warnings=warnings,
    )


def select_projects(
    profile: ProfileData,
    jd_analysis: JDAnalysis,
    aliases: AlignmentAliases | None = None,
) -> tuple[list[SelectedProject], list[OmittedProject]]:
    """Select projects that match the JD track or explicit requirements."""
    alignment_aliases = aliases or AlignmentAliases()
    selected: list[SelectedProject] = []
    omitted: list[OmittedProject] = []
    jd_terms = _jd_terms(jd_analysis)

    for project in profile.projects:
        alignment = _project_alignment(
            project,
            jd_analysis.classification.suggested_track,
            jd_terms,
            alignment_aliases,
        )
        if alignment and project.evidence_refs:
            selected.append(
                SelectedProject(
                    project_id=project.id,
                    reason=_project_reason(project, alignment),
                    jd_alignment=alignment,
                    risk_notes=_project_risk_notes(project),
                )
            )
            continue

        omitted.append(
            OmittedProject(
                project_id=project.id,
                reason="No strong deterministic match with the JD requirements or selected track.",
            )
        )

    return selected, omitted


def select_experience(profile: ProfileData, selected_track: str) -> list[ExperienceSelection]:
    """Include experience when its declared tracks match the JD track."""
    included: list[ExperienceSelection] = []
    for experience in profile.experience:
        if selected_track in experience.relevant_tracks and experience.evidence_refs:
            included.append(
                ExperienceSelection(
                    experience_id=experience.id,
                    depth="full",
                    reason=f"Experience is directly aligned with the {selected_track} track.",
                )
            )
    return included


def select_skills(
    profile: ProfileData,
    jd_analysis: JDAnalysis,
    selected_projects: list[SelectedProject],
    aliases: AlignmentAliases | None = None,
) -> tuple[list[SkillPlanItem], list[BlockedSkill], list[str]]:
    """Select supported skills and block unsupported JD-requested skills."""
    alignment_aliases = aliases or AlignmentAliases()
    state = SkillSelectionState(
        skill_index=_skill_index(profile.skills),
        selected_items={},
        blocked={},
        alias_warnings=set(),
        aliases=alignment_aliases,
    )

    for requested_skill in jd_analysis.requirements.must_have_skills:
        _add_requested_skill(
            requested_skill,
            "required_by_jd",
            state,
        )

    for requested_skill in jd_analysis.requirements.nice_to_have_skills:
        _add_requested_skill(
            requested_skill,
            "preferred_by_jd",
            state,
        )

    for requested_tool in jd_analysis.requirements.tools_explicitly_mentioned:
        if _match_skill(requested_tool, state.skill_index, alignment_aliases).skill is None:
            state.blocked.setdefault(
                _normalize(requested_tool),
                BlockedSkill(skill_name=requested_tool, reason="unsupported"),
            )

    _add_project_central_skills(profile, selected_projects, state.selected_items)
    return (
        list(state.selected_items.values()),
        list(state.blocked.values()),
        sorted(state.alias_warnings),
    )


def create_bullet_specs(
    jd_analysis: JDAnalysis,
    selected_projects: list[SelectedProject],
    included_experience: list[ExperienceSelection],
    profile: ProfileData,
) -> list[BulletSpec]:
    """Create bullet specifications without writing final CV bullet text."""
    project_by_id = {project.id: project for project in profile.projects}
    experience_by_id = {experience.id: experience for experience in profile.experience}
    specs: list[BulletSpec] = []

    for selected_project in selected_projects:
        project = project_by_id[selected_project.project_id]
        specs.append(_project_bullet_spec(jd_analysis, selected_project, project))

    for selected_experience in included_experience:
        experience = experience_by_id[selected_experience.experience_id]
        specs.append(
            BulletSpec(
                target_section="experience",
                source_id=experience.id,
                action="Documented",
                recruiter_value=_first_or_default(
                    jd_analysis.requirements.responsibilities,
                    "role-relevant engineering work",
                ),
                technical_detail=f"within {experience.organization}",
                tools_or_methods=[],
                validation_or_result=_first_or_default(
                    experience.bullets_source,
                    "Evidence available in profile references.",
                ),
                source_claims=experience.bullets_source,
                recruiter_context=(
                    f"{experience.role} experience connected to "
                    f"{jd_analysis.job.role_title} responsibilities."
                ),
                technical_context=f"Use only documented work from {experience.organization}.",
                quality_notes=[
                    "Do not inflate responsibility, ownership, or seniority.",
                    "Keep the bullet specific enough for a technical manager.",
                ],
                evidence_refs=experience.evidence_refs,
                inflation_risk="low",
                notes_for_writer=(
                    "Use only the experience evidence available in ProfileData; "
                    "do not infer ownership or seniority."
                ),
            )
        )

    return specs


def collect_warnings(
    jd_analysis: JDAnalysis,
    blocked_skills: list[BlockedSkill],
    selected_projects: list[SelectedProject],
    alias_warnings: list[str] | None = None,
) -> list[str]:
    """Collect human-review warnings for the proposed plan."""
    warnings: list[str] = []
    warnings.extend(alias_warnings or [])
    if blocked_skills:
        blocked_names = ", ".join(skill.skill_name for skill in blocked_skills)
        warnings.append(f"JD mentions unsupported skills/tools: {blocked_names}.")
    if not selected_projects:
        warnings.append("No project was selected by deterministic matching.")
    if jd_analysis.classification.confidence < 0.8:
        warnings.append("JD classification confidence is below 0.80.")
    return warnings


def _add_requested_skill(
    requested_skill: str,
    reason: str,
    state: SkillSelectionState,
) -> None:
    match = _match_skill(requested_skill, state.skill_index, state.aliases)
    if match.skill is None:
        state.blocked.setdefault(
            _normalize(requested_skill),
            BlockedSkill(skill_name=requested_skill, reason="unsupported"),
        )
        return

    if not match.skill.evidence_refs:
        state.blocked.setdefault(
            _normalize(requested_skill),
            BlockedSkill(skill_name=requested_skill, reason="unsupported"),
        )
        return

    state.selected_items.setdefault(
        match.skill.id,
        SkillPlanItem(
            skill_id=match.skill.id,
            reason=reason,
            evidence_refs=match.skill.evidence_refs,
        ),
    )
    if match.matched_via_alias is not None:
        state.alias_warnings.add(
            f"{requested_skill} matched via alias to {match.matched_via_alias}; "
            "review wording before final CV."
        )


def _add_project_central_skills(
    profile: ProfileData,
    selected_projects: list[SelectedProject],
    selected_items: dict[str, SkillPlanItem],
) -> None:
    skill_by_id = {skill.id: skill for skill in profile.skills}
    selected_project_ids = {project.project_id for project in selected_projects}

    for project in profile.projects:
        if project.id not in selected_project_ids:
            continue

        for skill_id in project.skills_used:
            skill = skill_by_id.get(skill_id)
            if skill is None or skill.id in selected_items:
                continue
            if skill.display_policy in {DisplayPolicy.CONTEXTUAL, DisplayPolicy.AVOID_BY_DEFAULT}:
                continue
            if not skill.evidence_refs and not project.evidence_refs:
                continue

            selected_items[skill.id] = SkillPlanItem(
                skill_id=skill.id,
                reason="central_to_selected_project",
                evidence_refs=skill.evidence_refs or project.evidence_refs,
            )


def _project_bullet_spec(
    jd_analysis: JDAnalysis,
    selected_project: SelectedProject,
    project: Project,
) -> BulletSpec:
    explicit_tools = _normalized_items(jd_analysis.requirements.tools_explicitly_mentioned)
    must_have_skills = _normalized_items(jd_analysis.requirements.must_have_skills)
    aligned_tools = [
        item
        for item in selected_project.jd_alignment
        if _normalize(item) in explicit_tools or _normalize(item) in must_have_skills
    ]
    return BulletSpec(
        target_section="projects",
        source_id=project.id,
        action="Built",
        recruiter_value=_first_or_default(
            jd_analysis.requirements.responsibilities,
            "a role-relevant technical project",
        ),
        technical_detail=_technical_detail(
            aligned_tools,
            jd_analysis.classification.suggested_track,
        ),
        tools_or_methods=aligned_tools,
        validation_or_result=_project_validation_or_result(project),
        source_claims=_project_source_claims(project),
        recruiter_context=_project_recruiter_context(jd_analysis, project),
        technical_context=_project_technical_context(selected_project, project),
        quality_notes=_project_quality_notes(project),
        evidence_refs=project.evidence_refs,
        inflation_risk="low",
        notes_for_writer=(
            "Draft this from project allowed_claims only; keep wording clear for recruiters "
            "and defensible for technical interviewers."
        ),
    )


def _project_alignment(
    project: Project,
    selected_track: str,
    jd_terms: set[str],
    aliases: AlignmentAliases,
) -> list[str]:
    alignment: list[str] = []
    if selected_track in project.relevant_tracks:
        alignment.append(selected_track)

    for skill in project.skills_used:
        if _normalize(skill) in jd_terms:
            alignment.append(skill)

    for jd_term, alias_values in aliases.skill_aliases.items():
        if _normalize(jd_term) not in jd_terms:
            continue
        for alias_value in alias_values:
            if _normalize(alias_value) in _normalized_items(project.skills_used):
                alignment.append(f"{jd_term} via {alias_value}")

    return _dedupe_preserving_order(alignment)


def _project_reason(project: Project, alignment: list[str]) -> str:
    aligned = ", ".join(alignment)
    return f"{project.name} aligns with {aligned} and has evidence references."


def _project_risk_notes(project: Project) -> list[str]:
    if not project.forbidden_claims:
        return []
    return ["Respect forbidden_claims when drafting final bullets."]


def _project_source_claims(project: Project) -> list[str]:
    return project.allowed_claims[:2]


def _project_recruiter_context(jd_analysis: JDAnalysis, project: Project) -> str:
    purpose = _first_or_default(
        jd_analysis.requirements.responsibilities,
        "role-relevant project work",
    )
    return f"{project.name} should show fit for {purpose}."


def _project_technical_context(selected_project: SelectedProject, project: Project) -> str:
    alignment = ", ".join(selected_project.jd_alignment)
    tools = ", ".join(project.skills_used)
    return f"Use project evidence around {alignment}; profile skills used include {tools}."


def _project_quality_notes(project: Project) -> list[str]:
    notes = [
        "Open with recruiter-readable value, then include technical detail.",
        "Use only source_claims and evidence_refs; do not add new tools or results.",
    ]
    if project.team_context:
        notes.append(f"Team context: {project.team_context}")
    if project.forbidden_claims:
        notes.append(f"Forbidden claims: {'; '.join(project.forbidden_claims)}")
    return notes


def _project_validation_or_result(project: Project) -> str:
    if not project.allowed_claims:
        return "Evidence available in project references."
    return f"Use this allowed claim as result evidence: {project.allowed_claims[0]}"


def _jd_terms(jd_analysis: JDAnalysis) -> set[str]:
    values = [
        jd_analysis.classification.suggested_track,
        *jd_analysis.requirements.must_have_skills,
        *jd_analysis.requirements.nice_to_have_skills,
        *jd_analysis.requirements.tools_explicitly_mentioned,
    ]
    return _normalized_items(values)


def _skill_index(skills: list[Skill]) -> dict[str, Skill]:
    index: dict[str, Skill] = {}
    for skill in skills:
        index[_normalize(skill.id)] = skill
        index[_normalize(skill.name)] = skill
    return index


def _match_skill(
    requested_name: str,
    skill_index: dict[str, Skill],
    aliases: AlignmentAliases,
) -> SkillMatch:
    direct_skill = skill_index.get(_normalize(requested_name))
    if direct_skill is not None:
        return SkillMatch(requested_name=requested_name, skill=direct_skill)

    for alias_value in _alias_values_for(requested_name, aliases):
        alias_skill = skill_index.get(_normalize(alias_value))
        if alias_skill is not None:
            return SkillMatch(
                requested_name=requested_name,
                skill=alias_skill,
                matched_via_alias=alias_value,
            )

    return SkillMatch(
        requested_name=requested_name,
        skill=None,
    )


def _alias_values_for(requested_name: str, aliases: AlignmentAliases) -> list[str]:
    normalized_requested = _normalize(requested_name)
    for alias_key, alias_values in aliases.skill_aliases.items():
        if _normalize(alias_key) == normalized_requested:
            return alias_values
    return []


def _technical_detail(aligned_tools: list[str], selected_track: str) -> str:
    if aligned_tools:
        return f"using {', '.join(aligned_tools)}"
    return f"aligned with the {selected_track} track"


def _first_or_default(values: list[str], default: str) -> str:
    return values[0] if values else default


def _normalized_items(values: list[str]) -> set[str]:
    return {_normalize(value) for value in values}


def _normalize(value: str) -> str:
    return normalize_skill_key(value)


def _dedupe_preserving_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        key = _normalize(value)
        if key in seen:
            continue
        seen.add(key)
        result.append(value)
    return result
