"""Tests for JDAnalysis validators."""

from copy import deepcopy

import yaml

from cv_generator.schemas import JDAnalysis, ReportStatus
from cv_generator.validators import validate_jd_analysis


def load_analysis_data() -> dict:
    with open("data/examples/fictional_jd_analysis.yaml", "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def test_fictional_jd_analysis_passes():
    analysis = JDAnalysis.model_validate(load_analysis_data())

    report = validate_jd_analysis(analysis)

    assert report.status == ReportStatus.PASS


def test_jd_analysis_blocks_skill_without_source_span():
    data = load_analysis_data()
    data["requirements"]["must_have_skills"].append("Tableau")
    analysis = JDAnalysis.model_validate(data)

    report = validate_jd_analysis(analysis)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "jd_requirement_has_source_span" for check in report.hard_checks)


def test_jd_analysis_blocks_source_quote_not_found_in_text():
    data = load_analysis_data()
    data["source_spans"][0] = deepcopy(data["source_spans"][0])
    data["source_spans"][0]["quote"] = "This sentence is not in the source JD."
    analysis = JDAnalysis.model_validate(data)

    report = validate_jd_analysis(analysis)

    assert report.status == ReportStatus.BLOCKED
    assert any(check.id == "jd_source_quote_in_text" for check in report.hard_checks)


def test_jd_analysis_warns_on_low_classification_confidence():
    data = load_analysis_data()
    data["classification"]["confidence"] = 0.42
    analysis = JDAnalysis.model_validate(data)

    report = validate_jd_analysis(analysis)

    assert report.status == ReportStatus.NEEDS_HUMAN_REVIEW
    assert any(check.id == "jd_classification_confidence" for check in report.hard_checks)


def test_jd_analysis_warns_when_remote_role_has_location_constraints():
    data = load_analysis_data()
    data["job"]["modality"] = "remote"
    analysis = JDAnalysis.model_validate(data)

    report = validate_jd_analysis(analysis)

    assert report.status == ReportStatus.NEEDS_HUMAN_REVIEW
    assert any(
        check.id == "jd_remote_role_has_location_constraints" for check in report.hard_checks
    )
