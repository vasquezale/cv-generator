"""Tests for deterministic LaTeX rendering and validation."""

from pathlib import Path

from cv_generator.latex_renderer import LatexRenderError, render_latex_cv
from cv_generator.latex_validator import validate_latex_document
from cv_generator.schemas import DraftCV, ReportStatus
from tests.fixture_helpers import load_yaml


def load_demo_draft_cv():
    return DraftCV.model_validate(load_yaml("data/examples/fictional_draft_cv.yaml"))


def load_template():
    return Path("templates/latex/harvard_cv.tex").read_text(encoding="utf-8")


def test_render_latex_cv_replaces_template_slots():
    draft_cv = load_demo_draft_cv()

    tex = render_latex_cv(draft_cv, load_template())

    assert "<<CANDIDATE_NAME>>" not in tex
    assert "<<SECTIONS>>" not in tex
    assert r"\cvname{JORDAN RIVERA}" in tex
    assert r"\sectionline{Education}" in tex
    assert r"\sectionline{Academic Projects}" in tex
    assert "Signal Quality Dashboard" in tex
    assert "Built a dashboard" in tex
    assert r"\sectionline{Technical Skills}" in tex


def test_render_latex_cv_uses_real_contact_links_in_requested_order():
    draft_cv = load_demo_draft_cv()

    tex = render_latex_cv(draft_cv, load_template())

    linkedin_index = tex.index(r"\href{https://www.linkedin.com/in/example}")
    github_index = tex.index(r"\href{https://github.com/example}")
    assert linkedin_index < github_index


def test_render_latex_cv_escapes_special_characters():
    draft_data = load_yaml("data/examples/fictional_draft_cv.yaml")
    draft_data["candidate"]["full_name"] = "Jordan A&B_100%"
    draft_data["projects"][0]["bullets"] = ["Built 100% of A&B signal_checks."]
    draft_cv = DraftCV.model_validate(draft_data)

    tex = render_latex_cv(draft_cv, load_template())

    assert r"JORDAN A\&B\_100\%" in tex
    assert r"Built 100\% of A\&B signal\_checks." in tex


def test_render_latex_cv_applies_controlled_bold_keywords():
    draft_data = load_yaml("data/examples/fictional_draft_cv.yaml")
    draft_data["bold_keywords"] = ["Python", "signal quality"]
    draft_cv = DraftCV.model_validate(draft_data)

    tex = render_latex_cv(draft_cv, load_template())

    assert r"\textbf{signal quality}" in tex
    assert r"\textbf{Python}" in tex


def test_render_latex_cv_can_inline_languages_with_skills():
    draft_data = load_yaml("data/examples/fictional_draft_cv.yaml")
    draft_data["skills_layout"] = "compact_with_languages"
    draft_cv = DraftCV.model_validate(draft_data)

    tex = render_latex_cv(draft_cv, load_template())

    assert r"\textbf{Languages:}" in tex
    assert r"\sectionline{Languages}" not in tex


def test_render_latex_cv_renders_project_title_with_comma_separated_tools():
    draft_data = load_yaml("data/examples/fictional_draft_cv.yaml")
    draft_data["projects"][0]["display_tools"] = ["Python", "dashboards", "Git"]
    draft_cv = DraftCV.model_validate(draft_data)

    tex = render_latex_cv(draft_cv, load_template())

    assert r"\projecttitle{Signal Quality Dashboard}{Python, dashboards, Git}" in tex


def test_render_latex_cv_rejects_template_without_required_slots():
    draft_cv = load_demo_draft_cv()

    try:
        render_latex_cv(draft_cv, r"\begin{document}\end{document}")
    except LatexRenderError as exc:
        assert "placeholders" in str(exc)
    else:
        raise AssertionError("Expected LatexRenderError")


def test_validate_latex_document_passes_rendered_demo():
    draft_cv = load_demo_draft_cv()
    tex = render_latex_cv(draft_cv, load_template())

    report = validate_latex_document(tex, draft_cv)

    assert report.status == ReportStatus.PASS


def test_validate_latex_document_blocks_unresolved_placeholders():
    tex = load_template()

    report = validate_latex_document(tex)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "latex_placeholders_replaced" for check in report.hard_checks)


def test_validate_latex_document_blocks_missing_draft_cv_content():
    draft_cv = load_demo_draft_cv()
    tex = render_latex_cv(draft_cv, load_template()).replace("Signal Quality Dashboard", "")

    report = validate_latex_document(tex, draft_cv)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "latex_contains_draft_cv_content" for check in report.hard_checks)


def test_validate_latex_document_blocks_unbalanced_braces():
    draft_cv = load_demo_draft_cv()
    tex = render_latex_cv(draft_cv, load_template()) + "{"

    report = validate_latex_document(tex, draft_cv)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "latex_braces_balanced" for check in report.hard_checks)
