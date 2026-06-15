"""Pydantic contracts for profile data, CV plans, and validation reports."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator


class DisplayPolicy(str, Enum):
    ALWAYS = "always"
    IF_REQUESTED = "if_requested"
    IF_RELEVANT = "if_relevant"
    CONTEXTUAL = "contextual"
    AVOID_BY_DEFAULT = "avoid_by_default"


class CheckStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"


class ReportStatus(str, Enum):
    PASS = "pass"
    NEEDS_HUMAN_REVIEW = "needs_human_review"
    BLOCKED = "blocked"


class JDSourceType(str, Enum):
    PDF = "pdf"
    TEXT = "text"
    URL = "url"


class Candidate(BaseModel):
    full_name: str
    location: str
    email: str
    phone: str
    linkedin: str | None = None
    linkedin_label: str | None = None
    github: str | None = None
    github_label: str | None = None
    portfolio: str | None = None
    portfolio_label: str | None = None


class Preferences(BaseModel):
    section_order: list[str] = Field(
        default_factory=lambda: ["education", "projects", "experience", "skills", "languages"]
    )
    template_style: Literal["harvard"] = "harvard"
    default_language: Literal["en", "es"] = "en"
    allow_two_pages: bool = True
    max_pages: int = Field(default=2, ge=1, le=2)
    include_summary_by_default: bool = False
    include_target_role_by_default: bool = False
    skills_layout: Literal["grouped", "compact_with_languages"] = "grouped"


class Education(BaseModel):
    id: str
    institution: str
    program: str
    location: str
    start_date: str
    expected_end_date: str | None = None
    status: str
    display_date: str | None = None
    evidence_refs: list[str]


class Experience(BaseModel):
    id: str
    organization: str
    role: str
    location: str
    start_date: str
    end_date: str
    display_organization: str | None = None
    display_location: str | None = None
    display_date: str | None = None
    bullets_source: list[str] = Field(default_factory=list)
    relevant_tracks: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)


class Project(BaseModel):
    id: str
    name: str
    context: Literal["academic", "personal", "professional", "portfolio"]
    team_context: str | None = None
    display_title: str | None = None
    display_context: str | None = None
    display_tools: list[str] = Field(default_factory=list)
    allowed_claims: list[str]
    forbidden_claims: list[str] = Field(default_factory=list)
    evidence_refs: list[str]
    relevant_tracks: list[str] = Field(default_factory=list)
    skills_used: list[str] = Field(default_factory=list)


class Skill(BaseModel):
    id: str
    name: str
    category: str
    evidence_refs: list[str] = Field(default_factory=list)
    display_policy: DisplayPolicy = DisplayPolicy.IF_RELEVANT


class Language(BaseModel):
    name: str
    level: str


class ProfileData(BaseModel):
    candidate: Candidate
    preferences: Preferences = Field(default_factory=Preferences)
    education: list[Education]
    experience: list[Experience] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    skills: list[Skill] = Field(default_factory=list)
    languages: list[Language] = Field(default_factory=list)


class AlignmentAliases(BaseModel):
    skill_aliases: dict[str, list[str]] = Field(default_factory=dict)


class BulletPolicy(BaseModel):
    forbidden_weak_verbs: list[str] = Field(default_factory=list)
    preferred_action_verbs: list[str] = Field(default_factory=list)
    required_spec_fields: list[str] = Field(default_factory=list)
    warning_when_missing: list[str] = Field(default_factory=list)


class Job(BaseModel):
    company: str
    role_title: str
    url: HttpUrl | None = None
    location: str | None = None
    modality: Literal["onsite", "hybrid", "remote", "unknown"] = "unknown"
    country_context: str | None = None


class JDClassification(BaseModel):
    seniority: Literal["internship", "entry_level", "junior", "mid", "senior", "unknown"]
    suggested_track: str
    confidence: float = Field(ge=0.0, le=1.0)


class Requirements(BaseModel):
    must_have_skills: list[str] = Field(default_factory=list)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    tools_explicitly_mentioned: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    language_requirements: list[str] = Field(default_factory=list)
    location_constraints: list[str] = Field(default_factory=list)


class FitSignals(BaseModel):
    strong_matches: list[str] = Field(default_factory=list)
    partial_matches: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)


class SourceSpan(BaseModel):
    field: str
    quote: str
    source: Literal["job_description"]
    item: str | None = None
    inference: bool = False


class JDSource(BaseModel):
    source_type: JDSourceType
    source_path: str | None = None
    original_filename: str | None = None
    file_sha256: str | None = None
    extracted_text: str
    page_count: int | None = None
    extracted_at_utc: str | None = None
    extraction_warnings: list[str] = Field(default_factory=list)


class JDAnalysis(BaseModel):
    source: JDSource
    job: Job
    classification: JDClassification
    requirements: Requirements
    fit_signals: FitSignals
    source_spans: list[SourceSpan] = Field(default_factory=list)


class SelectedProject(BaseModel):
    project_id: str
    reason: str
    jd_alignment: list[str] = Field(default_factory=list)
    risk_notes: list[str] = Field(default_factory=list)
    display_title: str | None = None
    display_context: str | None = None
    display_tools: list[str] = Field(default_factory=list)


class OmittedProject(BaseModel):
    project_id: str
    reason: str


class ExperienceSelection(BaseModel):
    experience_id: str
    depth: Literal["full", "reduced", "mention_only"]
    reason: str


class SkillPlanItem(BaseModel):
    skill_id: str
    reason: Literal[
        "required_by_jd",
        "preferred_by_jd",
        "central_to_selected_project",
        "core_track_skill",
    ]
    evidence_refs: list[str] = Field(default_factory=list)


class BlockedSkill(BaseModel):
    skill_name: str
    reason: Literal["unsupported", "forbidden", "not_justified_for_role"]


class BulletSpec(BaseModel):
    bullet_id: str = "main"
    target_section: Literal["projects", "experience"]
    source_id: str
    action: str
    recruiter_value: str
    technical_detail: str
    tools_or_methods: list[str] = Field(default_factory=list)
    validation_or_result: str | None = None
    source_claims: list[str] = Field(default_factory=list)
    recruiter_context: str = ""
    technical_context: str = ""
    quality_notes: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    inflation_risk: Literal["low", "medium", "high"]
    notes_for_writer: str = ""


class PlanApproval(BaseModel):
    reviewed_by: str
    reviewed_at: str
    decision: Literal["approved", "rejected", "needs_changes"]
    approved_warnings: list[str] = Field(default_factory=list)
    approval_notes: str = ""


class CVPlan(BaseModel):
    company: str
    role_title: str
    selected_track: str
    target_language: Literal["en", "es"] = "en"
    template_style: Literal["harvard"] = "harvard"
    section_order: list[str]
    include_summary: bool = False
    include_target_role: bool = False
    selected_projects: list[SelectedProject] = Field(default_factory=list)
    omitted_projects: list[OmittedProject] = Field(default_factory=list)
    included_experience: list[ExperienceSelection] = Field(default_factory=list)
    included_skills: list[SkillPlanItem] = Field(default_factory=list)
    blocked_skills: list[BlockedSkill] = Field(default_factory=list)
    bullet_specs: list[BulletSpec] = Field(default_factory=list)
    bold_keywords: list[str] = Field(default_factory=list)
    human_review_required: bool = False
    approval: PlanApproval | None = None
    warnings: list[str] = Field(default_factory=list)

    @field_validator("section_order")
    @classmethod
    def section_order_must_not_be_empty(cls, value: list[str]) -> list[str]:
        """Require an explicit, non-duplicated section order."""
        if not value:
            raise ValueError("section_order must not be empty")
        if len(value) != len(set(value)):
            raise ValueError("section_order must not contain duplicate sections")
        return value


class DraftBullet(BaseModel):
    bullet_id: str = "main"
    source_id: str
    target_section: Literal["projects", "experience"]
    text: str = Field(min_length=1)
    evidence_refs: list[str] = Field(default_factory=list)
    used_claims: list[str] = Field(default_factory=list)
    used_tools: list[str] = Field(default_factory=list)
    needs_review: bool = False
    review_notes: list[str] = Field(default_factory=list)
    language: Literal["en", "es"] | None = None


class DraftBulletSet(BaseModel):
    draft_bullets: list[DraftBullet]


class DraftCVEducationItem(BaseModel):
    education_id: str
    institution: str
    program: str
    location: str
    start_date: str
    expected_end_date: str | None = None
    status: str
    display_date: str | None = None
    evidence_refs: list[str] = Field(default_factory=list)


class DraftCVProjectItem(BaseModel):
    project_id: str
    name: str
    context: Literal["academic", "personal", "professional", "portfolio"]
    team_context: str | None = None
    display_title: str | None = None
    display_context: str | None = None
    display_tools: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)


class DraftCVExperienceItem(BaseModel):
    experience_id: str
    organization: str
    role: str
    location: str
    start_date: str
    end_date: str
    display_organization: str | None = None
    display_location: str | None = None
    display_date: str | None = None
    depth: Literal["full", "reduced", "mention_only"]
    bullets: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)


class DraftCVSkillGroup(BaseModel):
    category: str
    skills: list[str]


class DraftCVLanguageItem(BaseModel):
    name: str
    level: str


class DraftCV(BaseModel):
    company: str
    role_title: str
    target_language: Literal["en", "es"] = "en"
    template_style: Literal["harvard"] = "harvard"
    section_order: list[str]
    include_summary: bool = False
    include_target_role: bool = False
    skills_layout: Literal["grouped", "compact_with_languages"] = "grouped"
    candidate: Candidate
    education: list[DraftCVEducationItem] = Field(default_factory=list)
    projects: list[DraftCVProjectItem] = Field(default_factory=list)
    experience: list[DraftCVExperienceItem] = Field(default_factory=list)
    skill_groups: list[DraftCVSkillGroup] = Field(default_factory=list)
    languages: list[DraftCVLanguageItem] = Field(default_factory=list)
    bold_keywords: list[str] = Field(default_factory=list)
    source_plan_warnings: list[str] = Field(default_factory=list)

    @field_validator("section_order")
    @classmethod
    def draft_section_order_must_not_be_empty(cls, value: list[str]) -> list[str]:
        """Require renderer-ready section order to be explicit."""
        if not value:
            raise ValueError("section_order must not be empty")
        if len(value) != len(set(value)):
            raise ValueError("section_order must not contain duplicate sections")
        return value


class ValidationCheck(BaseModel):
    id: str
    status: CheckStatus
    message: str
    affected_section: str | None = None


class ValidationReport(BaseModel):
    status: ReportStatus
    hard_checks: list[ValidationCheck]
    soft_checks: list[ValidationCheck] = Field(default_factory=list)
    human_review_required: bool = False
    reasons: list[str] = Field(default_factory=list)
