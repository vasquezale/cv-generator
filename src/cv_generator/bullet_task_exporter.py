"""Export agent-ready bullet-writing tasks without calling an LLM API."""

from __future__ import annotations

import yaml

from cv_generator.schemas import BulletPolicy, BulletSpec, CVPlan, JDAnalysis, ProfileData
from cv_generator.text_normalization import (
    contains_skill_term,
    normalize_skill_key,
    remove_skill_terms,
)


def export_bullet_task(
    profile: ProfileData,
    jd_analysis: JDAnalysis,
    plan: CVPlan,
    bullet_policy: BulletPolicy,
) -> str:
    """Create a Markdown task for an external CLI or chat-based agent."""
    payload = {
        "company": plan.company,
        "role_title": plan.role_title,
        "target_language": plan.target_language,
        "selected_track": plan.selected_track,
        "bullet_specs": _safe_bullet_specs_for_task(profile, plan),
    }
    policy_payload = bullet_policy.model_dump(mode="json")
    constraints_payload = _plan_constraints_for_task(profile, plan)
    project_payload = _safe_project_evidence_for_task(profile, plan, constraints_payload)

    return "\n".join(
        [
            "# Bullet Writing Task",
            "",
            "You are drafting CV bullets from structured, evidence-based specs.",
            "Do not invent tools, metrics, employers, ownership, or outcomes.",
            "Use only the provided source claims, evidence references, and policy.",
            "",
            "## Editorial Rules",
            "",
            "- Start each bullet with a concrete action verb.",
            "- Avoid weak verbs from `forbidden_weak_verbs`.",
            "- Balance recruiter-readable value with technical detail.",
            "- Preserve academic/team context when provided.",
            "- Do not contradict forbidden claims.",
            "- Do not mention `blocked_skills` in final bullet text.",
            "- Do not mention `disallowed_contextual_tools` in final bullet text.",
            "- Only mention tools listed in `allowed_tools_for_bullets` or a bullet spec.",
            "- If the JD asks for a blocked skill, do not imply experience with it.",
            "- If evidence is insufficient, return `needs_review: true` for that bullet.",
            "",
            "## Expected Output YAML",
            "",
            "```yaml",
            "draft_bullets:",
            "  - bullet_id: example_bullet_id",
            "    source_id: proj_example",
            "    target_section: projects",
            "    text: Developed ...",
            "    evidence_refs:",
            "      - repo:example",
            "    used_claims:",
            "      - Built a validated example workflow from the approved source claims.",
            "    used_tools:",
            "      - Python",
            "    needs_review: false",
            "    review_notes: []",
            "    language: en",
            "```",
            "",
            "## Bullet Policy",
            "",
            "```yaml",
            yaml.safe_dump(policy_payload, sort_keys=False, allow_unicode=True).strip(),
            "```",
            "",
            "## Plan Constraints",
            "",
            "```yaml",
            yaml.safe_dump(
                constraints_payload,
                sort_keys=False,
                allow_unicode=True,
            ).strip(),
            "```",
            "",
            "## JD Summary",
            "",
            "```yaml",
            yaml.safe_dump(
                {
                    "company": jd_analysis.job.company,
                    "role_title": jd_analysis.job.role_title,
                    "requirements": jd_analysis.requirements.model_dump(mode="json"),
                },
                sort_keys=False,
                allow_unicode=True,
            ).strip(),
            "```",
            "",
            "## Relevant Profile Evidence",
            "",
            "```yaml",
            yaml.safe_dump(project_payload, sort_keys=False, allow_unicode=True).strip(),
            "```",
            "",
            "## Bullet Specs",
            "",
            "```yaml",
            yaml.safe_dump(payload, sort_keys=False, allow_unicode=True).strip(),
            "```",
            "",
        ]
    )


def _plan_constraints_for_task(profile: ProfileData, plan: CVPlan) -> dict:
    included_skill_ids = [skill.skill_id for skill in plan.included_skills]
    included_skill_names = _skill_names_for_ids(profile, included_skill_ids)
    blocked_skills = [skill.skill_name for skill in plan.blocked_skills]
    allowed_tools = _allowed_tools_for_bullets(plan)
    disallowed_tools = _disallowed_contextual_tools(profile, plan, allowed_tools)

    return {
        "included_skills": included_skill_ids,
        "included_skill_names": included_skill_names,
        "blocked_skills": blocked_skills,
        "allowed_tools_for_bullets": allowed_tools,
        "disallowed_contextual_tools": disallowed_tools,
    }


def _safe_project_evidence_for_task(
    profile: ProfileData,
    plan: CVPlan,
    constraints: dict,
) -> list[dict]:
    relevant_project_ids = {spec.source_id for spec in plan.bullet_specs}
    allowed_tool_keys = {
        normalize_skill_key(tool) for tool in constraints["allowed_tools_for_bullets"]
    }
    safe_projects: list[dict] = []

    for project in profile.projects:
        if project.id not in relevant_project_ids:
            continue

        safe_projects.append(
            {
                "id": project.id,
                "name": project.name,
                "context": project.context,
                "team_context": project.team_context,
                "allowed_claims": project.allowed_claims,
                "forbidden_claims": project.forbidden_claims,
                "evidence_refs": project.evidence_refs,
                "relevant_tracks": project.relevant_tracks,
                "skills_allowed_for_this_plan": [
                    skill
                    for skill in project.skills_used
                    if normalize_skill_key(skill) in allowed_tool_keys
                ],
                "skills_not_allowed_for_this_plan": [
                    skill
                    for skill in project.skills_used
                    if normalize_skill_key(skill) not in allowed_tool_keys
                ],
            }
        )
    return safe_projects


def _safe_bullet_specs_for_task(profile: ProfileData, plan: CVPlan) -> list[dict]:
    constraints = _plan_constraints_for_task(profile, plan)
    blocked_terms = [
        *constraints["blocked_skills"],
        *constraints["disallowed_contextual_tools"],
    ]

    return [_safe_bullet_spec_for_task(spec, blocked_terms) for spec in plan.bullet_specs]


def _safe_bullet_spec_for_task(spec: BulletSpec, blocked_terms: list[str]) -> dict:
    data = spec.model_dump(mode="json")
    data["technical_context"] = _remove_blocked_terms(data["technical_context"], blocked_terms)
    data["quality_notes"] = [
        _remove_blocked_terms(note, blocked_terms)
        for note in data["quality_notes"]
        if not _contains_any_term(note, blocked_terms)
    ]
    data["tools_or_methods"] = [
        tool for tool in data["tools_or_methods"] if not _contains_any_term(tool, blocked_terms)
    ]
    return data


def _skill_names_for_ids(profile: ProfileData, skill_ids: list[str]) -> list[str]:
    skill_by_id = {skill.id: skill for skill in profile.skills}
    return [skill_by_id[skill_id].name for skill_id in skill_ids if skill_id in skill_by_id]


def _allowed_tools_for_bullets(plan: CVPlan) -> list[str]:
    allowed: dict[str, str] = {}
    for skill in plan.included_skills:
        allowed[normalize_skill_key(skill.skill_id)] = skill.skill_id

    for spec in plan.bullet_specs:
        for tool in spec.tools_or_methods:
            allowed.setdefault(normalize_skill_key(tool), tool.strip().lower())

    return [allowed[key] for key in sorted(allowed)]


def _disallowed_contextual_tools(
    profile: ProfileData,
    plan: CVPlan,
    allowed_tools: list[str],
) -> list[str]:
    relevant_project_ids = {spec.source_id for spec in plan.bullet_specs}
    allowed = {normalize_skill_key(tool) for tool in allowed_tools}
    disallowed: set[str] = set()

    for project in profile.projects:
        if project.id not in relevant_project_ids:
            continue
        for skill in project.skills_used:
            if normalize_skill_key(skill) not in allowed:
                disallowed.add(skill)

    return sorted(disallowed)


def _remove_blocked_terms(value: str, blocked_terms: list[str]) -> str:
    return remove_skill_terms(value, blocked_terms)


def _contains_any_term(value: str, terms: list[str]) -> bool:
    return any(contains_skill_term(value, term) for term in terms)
