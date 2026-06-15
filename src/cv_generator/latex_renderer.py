"""Deterministic LaTeX rendering from validated DraftCV content."""

from __future__ import annotations

import re
from collections.abc import Iterable

from cv_generator.schemas import (
    DraftCV,
    DraftCVEducationItem,
    DraftCVExperienceItem,
    DraftCVProjectItem,
    DraftCVSkillGroup,
)

_PLACEHOLDERS = {
    "<<CANDIDATE_NAME>>",
    "<<CONTACT_LINE_1>>",
    "<<CONTACT_LINE_2>>",
    "<<SECTIONS>>",
}

_LATEX_ESCAPE_MAP = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


class LatexRenderError(ValueError):
    """Raised when a LaTeX template cannot be rendered safely."""


def render_latex_cv(draft_cv: DraftCV, template_text: str) -> str:
    """Render DraftCV into the fixed Harvard-style LaTeX template."""
    if not template_has_expected_placeholders(template_text):
        raise LatexRenderError("LaTeX template is missing required renderer placeholders.")

    rendered = template_text
    replacements = {
        "<<CANDIDATE_NAME>>": _escape_latex(draft_cv.candidate.full_name.upper()),
        "<<CONTACT_LINE_1>>": _escape_latex(_contact_line_1(draft_cv)),
        "<<CONTACT_LINE_2>>": _render_contact_line_2(draft_cv),
        "<<SECTIONS>>": _render_sections(draft_cv),
    }

    for placeholder, replacement in replacements.items():
        rendered = rendered.replace(placeholder, replacement)
    return rendered


def template_has_expected_placeholders(template_text: str) -> bool:
    """Return whether the template exposes the slots required by this renderer."""
    return all(placeholder in template_text for placeholder in _PLACEHOLDERS)


def escape_latex_text(value: str) -> str:
    """Escape user/profile text before inserting it into LaTeX."""
    return _escape_latex(value)


def _render_sections(draft_cv: DraftCV) -> str:
    renderers = {
        "education": _render_education_section,
        "projects": _render_projects_section,
        "experience": _render_experience_section,
        "skills": _render_skills_section,
        "languages": _render_languages_section,
    }
    sections: list[str] = []
    for section_name in draft_cv.section_order:
        renderer = renderers.get(section_name)
        if renderer is None:
            continue
        section = renderer(draft_cv)
        if section:
            sections.append(section)
    return "\n\n".join(sections)


def _render_education_section(draft_cv: DraftCV) -> str:
    if not draft_cv.education:
        return ""
    entries = [_render_education_item(item) for item in draft_cv.education]
    return _section("Education", "\n".join(entries))


def _render_education_item(item: DraftCVEducationItem) -> str:
    dates = item.display_date or _date_range(item.start_date, item.expected_end_date)
    return "\n".join(
        [
            _command(
                "roleentry",
                item.institution,
                item.program,
                item.location,
                dates,
            ),
            r"\vspace{0.5em}",
        ]
    )


def _render_projects_section(draft_cv: DraftCV) -> str:
    if not draft_cv.projects:
        return ""
    entries = [
        _render_project_item(item, draft_cv.bold_keywords) for item in draft_cv.projects
    ]
    return _section(_project_section_label(draft_cv.projects), "\n".join(entries))


def _render_project_item(item: DraftCVProjectItem, bold_keywords: list[str]) -> str:
    context = item.display_context or item.team_context
    title = item.display_title or item.name
    tools = (
        ", ".join(item.display_tools)
        if item.display_tools
        else _project_context_label(item.context)
    )
    lines = []
    if context:
        lines.append(_command("projectcontext", context))
    lines.append(_command("projecttitle", title, tools))
    lines.extend(_render_bullets(item.bullets, bold_keywords))
    lines.append(r"\vspace{0.5em}")
    return "\n".join(lines)


def _render_experience_section(draft_cv: DraftCV) -> str:
    if not draft_cv.experience:
        return ""
    entries = [
        _render_experience_item(item, draft_cv.bold_keywords)
        for item in draft_cv.experience
    ]
    return _section("Experience", "\n".join(entries))


def _render_experience_item(item: DraftCVExperienceItem, bold_keywords: list[str]) -> str:
    lines = [
        _command(
            "roleentry",
            item.display_organization or item.organization,
            item.role,
            item.display_location or item.location,
            item.display_date or _date_range(item.start_date, item.end_date),
        )
    ]
    lines.extend(_render_bullets(item.bullets, bold_keywords))
    lines.append(r"\vspace{0.5em}")
    return "\n".join(lines)


def _render_skills_section(draft_cv: DraftCV) -> str:
    if not draft_cv.skill_groups and draft_cv.skills_layout != "compact_with_languages":
        return ""
    entries = [_render_skill_group(group) for group in draft_cv.skill_groups]
    if draft_cv.skills_layout == "compact_with_languages" and draft_cv.languages:
        entries.append(_render_language_line(draft_cv))
    return _section("Technical Skills", "\n".join(entries))


def _render_skill_group(group: DraftCVSkillGroup) -> str:
    skills = ", ".join(_escape_latex(skill) for skill in group.skills)
    return rf"\textbf{{{_escape_latex(_format_skill_category(group.category))}:}} {skills}\par"


def _render_languages_section(draft_cv: DraftCV) -> str:
    if draft_cv.skills_layout == "compact_with_languages":
        return ""
    if not draft_cv.languages:
        return ""
    return _section("Languages", rf"{_render_language_values(draft_cv)}\par")


def _render_bullets(bullets: list[str], item_bold_keywords: Iterable[str]) -> list[str]:
    if not bullets:
        return []
    bold_keywords = list(item_bold_keywords)
    lines = [r"\begin{tightitemize}"]
    lines.extend(rf"  \item {_render_text_with_bold(bullet, bold_keywords)}" for bullet in bullets)
    lines.append(r"\end{tightitemize}")
    return lines


def _render_language_line(draft_cv: DraftCV) -> str:
    return rf"\textbf{{Languages:}} {_render_language_values(draft_cv)}\par"


def _render_language_values(draft_cv: DraftCV) -> str:
    return "; ".join(
        f"{_escape_latex(language.name)}: {_escape_latex(language.level)}"
        for language in draft_cv.languages
    )


def _section(label: str, body: str) -> str:
    return "\n".join([_command("sectionline", label), body])


def _command(name: str, *args: str) -> str:
    rendered_args = "".join(f"{{{_escape_latex(arg)}}}" for arg in args)
    return rf"\{name}{rendered_args}"


def _contact_line_1(draft_cv: DraftCV) -> str:
    return " | ".join(
        item
        for item in [
            draft_cv.candidate.location,
            draft_cv.candidate.email,
            draft_cv.candidate.phone,
        ]
        if item
    )


def _render_contact_line_2(draft_cv: DraftCV) -> str:
    return " | ".join(
        item
        for item in [
            _contact_link(draft_cv.candidate.linkedin, draft_cv.candidate.linkedin_label),
            _contact_link(draft_cv.candidate.portfolio, draft_cv.candidate.portfolio_label),
            _contact_link(draft_cv.candidate.github, draft_cv.candidate.github_label),
        ]
        if item
    )


def _contact_link(url: str | None, label: str | None) -> str | None:
    if not url:
        return None
    display_label = label or _default_contact_label(url)
    if url.startswith(("http://", "https://")):
        return rf"\href{{{_escape_latex(url)}}}{{{_escape_latex(display_label)}}}"
    return _escape_latex(display_label)


def _default_contact_label(url: str) -> str:
    label = url.removeprefix("https://").removeprefix("http://").removeprefix("www.")
    return label.rstrip("/")


def _project_section_label(projects: list[DraftCVProjectItem]) -> str:
    contexts = {project.context for project in projects}
    if contexts == {"academic"}:
        return "Academic Projects"
    if "academic" in contexts:
        return "Academic & Technical Projects"
    return "Technical Projects"


def _project_context_label(context: str) -> str:
    labels = {
        "academic": "Academic project",
        "personal": "Personal project",
        "professional": "Professional project",
        "portfolio": "Portfolio project",
    }
    return labels.get(context, context.replace("_", " ").title())


def _format_skill_category(category: str) -> str:
    formatted = category.replace("_", " ").title()
    for original, replacement in {
        " Ai ": " AI ",
        "Ai ": "AI ",
        " Ai": " AI",
        " Ml ": " ML ",
        "Ml ": "ML ",
        " Ml": " ML",
        " Qa ": " QA ",
        "Qa ": "QA ",
        " Qa": " QA",
        " And ": " and ",
    }.items():
        formatted = formatted.replace(original, replacement)
    return formatted


def _date_range(start_date: str, end_date: str | None) -> str:
    if not end_date:
        return start_date
    if start_date == end_date:
        return start_date
    return f"{start_date} -- {end_date}"


def _render_text_with_bold(value: str, bold_keywords: list[str]) -> str:
    terms = [term for term in sorted(set(bold_keywords), key=len, reverse=True) if term]
    if not terms:
        return _escape_latex(value)

    pattern = re.compile("|".join(re.escape(term) for term in terms), flags=re.IGNORECASE)
    parts: list[str] = []
    last_end = 0
    for match in pattern.finditer(value):
        parts.append(_escape_latex(value[last_end : match.start()]))
        parts.append(rf"\textbf{{{_escape_latex(match.group(0))}}}")
        last_end = match.end()
    parts.append(_escape_latex(value[last_end:]))
    return "".join(parts)


def _escape_latex(value: str) -> str:
    return "".join(_LATEX_ESCAPE_MAP.get(character, character) for character in value)
