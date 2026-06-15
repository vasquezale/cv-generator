"""Basic validation for generated LaTeX CV documents."""

from __future__ import annotations

import re

from cv_generator.latex_renderer import escape_latex_text
from cv_generator.schemas import CheckStatus, DraftCV, ValidationCheck, ValidationReport
from cv_generator.validation_reports import report_from_checks


def validate_latex_document(tex_content: str, draft_cv: DraftCV | None = None) -> ValidationReport:
    """Validate generated LaTeX before compilation or human review."""
    checks = [
        _document_structure_check(tex_content),
        _placeholder_check(tex_content),
        _balanced_braces_check(tex_content),
    ]
    if draft_cv is not None:
        checks.extend(_draft_cv_presence_checks(tex_content, draft_cv))
    return report_from_checks(checks)


def _document_structure_check(tex_content: str) -> ValidationCheck:
    required_fragments = [
        r"\documentclass",
        r"\begin{document}",
        r"\end{document}",
    ]
    missing = [fragment for fragment in required_fragments if fragment not in tex_content]
    if missing:
        return ValidationCheck(
            id="latex_document_structure",
            status=CheckStatus.FAIL,
            message=f"LaTeX document is missing required fragments: {missing}.",
            affected_section="latex",
        )
    return ValidationCheck(
        id="latex_document_structure",
        status=CheckStatus.PASS,
        message="LaTeX document has basic document structure.",
        affected_section="latex",
    )


def _placeholder_check(tex_content: str) -> ValidationCheck:
    if "<<" in tex_content or ">>" in tex_content:
        return ValidationCheck(
            id="latex_placeholders_replaced",
            status=CheckStatus.FAIL,
            message="LaTeX document still contains unresolved template placeholders.",
            affected_section="latex",
        )
    return ValidationCheck(
        id="latex_placeholders_replaced",
        status=CheckStatus.PASS,
        message="LaTeX placeholders are replaced.",
        affected_section="latex",
    )


def _balanced_braces_check(tex_content: str) -> ValidationCheck:
    balance = 0
    escaped = False
    for character in tex_content:
        if escaped:
            escaped = False
            continue
        if character == "\\":
            escaped = True
            continue
        if character == "{":
            balance += 1
        elif character == "}":
            balance -= 1
        if balance < 0:
            break

    if balance != 0:
        return ValidationCheck(
            id="latex_braces_balanced",
            status=CheckStatus.FAIL,
            message="LaTeX document has unbalanced braces.",
            affected_section="latex",
        )
    return ValidationCheck(
        id="latex_braces_balanced",
        status=CheckStatus.PASS,
        message="LaTeX braces appear balanced.",
        affected_section="latex",
    )


def _draft_cv_presence_checks(tex_content: str, draft_cv: DraftCV) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    checks.extend(
        _required_text_checks(
            tex_content=tex_content,
            values=[
                draft_cv.candidate.full_name.upper(),
                *[item.institution for item in draft_cv.education],
                *[item.program for item in draft_cv.education],
                *[item.display_title or item.name for item in draft_cv.projects],
                *[bullet for item in draft_cv.projects for bullet in item.bullets],
                *[
                    item.display_organization or item.organization
                    for item in draft_cv.experience
                ],
                *[item.role for item in draft_cv.experience],
                *[skill for group in draft_cv.skill_groups for skill in group.skills],
                *[language.name for language in draft_cv.languages],
            ],
            check_id="latex_contains_draft_cv_content",
            affected_section="latex",
        )
    )
    checks.extend(_section_presence_checks(tex_content, draft_cv))
    return checks


def _required_text_checks(
    tex_content: str,
    values: list[str],
    check_id: str,
    affected_section: str,
) -> list[ValidationCheck]:
    checks: list[ValidationCheck] = []
    normalized_tex = _strip_bold_commands(tex_content)
    for value in values:
        if not value:
            continue
        expected = escape_latex_text(value)
        if expected not in tex_content and expected not in normalized_tex:
            checks.append(
                ValidationCheck(
                    id=check_id,
                    status=CheckStatus.FAIL,
                    message=f"LaTeX document is missing DraftCV content: {value}.",
                    affected_section=affected_section,
                )
            )
    return checks


def _strip_bold_commands(tex_content: str) -> str:
    return re.sub(r"\\textbf\{([^{}]*)\}", r"\1", tex_content)


def _section_presence_checks(tex_content: str, draft_cv: DraftCV) -> list[ValidationCheck]:
    labels: list[str] = []
    if draft_cv.education:
        labels.append("Education")
    if draft_cv.projects:
        labels.append("Projects")
    if draft_cv.experience:
        labels.append("Experience")
    if draft_cv.skill_groups:
        labels.append("Technical Skills")
    if draft_cv.languages and draft_cv.skills_layout != "compact_with_languages":
        labels.append("Languages")

    return _required_text_checks(
        tex_content=tex_content,
        values=labels,
        check_id="latex_contains_expected_sections",
        affected_section="latex",
    )
