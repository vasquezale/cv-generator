# CV Generator Product Spec

Status: Draft v0.1  
Owner: CV Generator project  
Last updated: 2026-06-13

## 1. Purpose

This project is a professional CV generation and validation workflow for tailored job applications.

The goal is not to create a free-form AI writer. The goal is to create a controlled system that:

- analyzes a job description;
- selects the most relevant profile evidence;
- plans a CV before drafting it;
- writes Harvard-style CV content;
- validates claims, skills, section order, and recruiter/technical balance;
- requires human approval before export.

The system must help candidates generate stronger CVs with less repetitive work while avoiding common AI failures: inflated claims, unjustified skills sections, weak project bullets, poor local recruiter fit, and inconsistent formatting.

## 2. Scope

The MVP should support:

- one candidate profile loaded from a portable profile pack;
- job description input as pasted text plus basic metadata;
- JD analysis;
- CV planning;
- bullet planning and drafting;
- skills selection;
- validation report generation;
- human review checkpoints;
- export-ready Markdown, DOCX, PDF, or LaTeX/Typst output after approval.

## 3. Non-Scope

The MVP should not:

- auto-submit job applications;
- send emails automatically;
- update external trackers automatically;
- scrape job boards at scale;
- act as an autonomous career agent;
- store secrets or personal data in a public repository;
- depend on any specific personal vault as a runtime source of truth;
- invent experience, metrics, ownership, or tool proficiency.

## 4. Product Principles

1. Human decision, AI assistance.
   The AI prepares, proposes, and explains. The candidate approves.

2. Evidence before wording.
   A CV claim is valid only if it maps to profile evidence, project evidence, coursework, or job history.

3. Configuration is not enforcement.
   YAML/JSON policy files help express rules, but validators enforce them.

4. Structured outputs before final prose.
   The model should produce intermediate structured objects before drafting final CV text.

5. Profile-specific section order.
   The engine validates against the active profile policy instead of hardcoding one universal CV order.

6. Harvard-style layout by template, not by LLM creativity.
   The final renderer owns layout. The LLM only fills approved content slots.

7. Local recruiter fit.
   CVs must be understandable to non-technical recruiters in the target market and still defensible for technical managers.

## 5. Core Workflow

```text
ProfileData + Job Description
        |
        v
JDAnalysis
        |
        v
CVPlan
        |
        v
Human review checkpoint: plan approval
        |
        v
External-agent bullet drafting
        |
        v
DraftBulletSet validation
        |
        v
ValidationReport
        |
        v
Human review checkpoint: fix, approve, or block
        |
        v
Render final CV
```

## 6. Contract 1: ProfileData

`ProfileData` is the portable source of truth for a candidate. It belongs to a profile pack and replaces the need to read a personal vault during generation.

### 6.1 Required Fields

```yaml
candidate:
  full_name: string
  location: string
  email: string
  phone: string
  linkedin: string
  github: string
  portfolio: string | null

preferences:
  section_order:
    - education
    - projects
    - experience
    - skills
    - languages
  template_style: harvard
  default_language: en
  allow_two_pages: true
  max_pages: 2
  include_summary_by_default: false
  include_target_role_by_default: false

education:
  - id: string
    institution: string
    program: string
    location: string
    start_date: string
    expected_end_date: string | null
    status: string
    evidence_refs: [string]

experience:
  - id: string
    organization: string
    role: string
    location: string
    start_date: string
    end_date: string
    bullets_source: [string]
    relevant_tracks: [string]
    evidence_refs: [string]

projects:
  - id: string
    name: string
    context: academic | personal | professional | portfolio
    team_context: string | null
    allowed_claims: [string]
    forbidden_claims: [string]
    evidence_refs: [string]
    relevant_tracks: [string]
    skills_used: [string]

skills:
  - id: string
    name: string
    category: string
    evidence_refs: [string]
    display_policy: always | if_requested | if_relevant | contextual

languages:
  - name: string
    level: string
```

### 6.2 ProfileData Rules

- Every project claim must map to `allowed_claims` or factual project evidence.
- A forbidden claim is blocked even if a model suggests it.
- Skills with `contextual` display policy are not forbidden. They should appear in the skills section only when the JD asks for them, when they are central to selected project evidence, or when the active profile policy provides a justified exception.
- Group projects are valid evidence, but authorship must not be overstated.
- Missing evidence means the system must downgrade the claim or request human input.

## 7. Contract 2: JDAnalysis

`JDAnalysis` is the structured interpretation of the job description.

### 7.1 Required Fields

```yaml
job:
  company: string
  role_title: string
  url: string | null
  location: string | null
  modality: onsite | hybrid | remote | unknown
  country_context: string | null

classification:
  seniority: internship | entry_level | junior | mid | senior | unknown
  suggested_track: embedded_test | electronics_hardware | data_analytics | applied_ml | engineering_support | software_ai_workflows | other
  confidence: number

requirements:
  required_skills: [string]
  preferred_skills: [string]
  responsibilities: [string]
  tools_mentioned: [string]
  education_requirements: [string]
  language_requirements: [string]

fit_signals:
  strong_matches: [string]
  partial_matches: [string]
  gaps: [string]
  red_flags: [string]

source_spans:
  - field: string
    quote: string
    source: job_description
```

### 7.2 JDAnalysis Rules

- Do not infer tools that are not present in the JD.
- Separate required skills from preferred skills.
- Separate JD facts from model interpretation.
- Red flags must be visible before CV drafting.
- If the JD is too vague, the system must mark uncertainty instead of overfitting.

## 8. Contract 3: CVPlan

`CVPlan` is the editorial plan before prose generation. It is the main human review object.

### 8.1 Required Fields

```yaml
metadata:
  company: string
  role_title: string
  selected_track: string
  target_language: en | es
  template_style: harvard

section_plan:
  section_order:
    - education
    - projects
    - experience
    - skills
    - languages
  include_summary: false
  include_target_role: false

project_selection:
  selected:
    - project_id: string
      reason: string
      jd_alignment: [string]
      risk_notes: [string]
  omitted:
    - project_id: string
      reason: string

experience_selection:
  included:
    - experience_id: string
      depth: full | reduced | mention_only
      reason: string
  omitted:
    - experience_id: string
      reason: string

skills_plan:
  included:
    - skill_id: string
      reason: required_by_jd | preferred_by_jd | central_to_selected_project | core_track_skill
      evidence_refs: [string]
  omitted:
    - skill_id: string
      reason: not_requested | weak_evidence | irrelevant_to_role | not_justified_for_role
  blocked:
    - skill_name: string
      reason: unsupported | forbidden | not_justified_for_role

bullet_specs:
  - target_section: projects | experience
    source_id: string
    action: string
    recruiter_value: string
    technical_detail: string
    tools_or_methods: [string]
    validation_or_result: string | null
    evidence_refs: [string]
    inflation_risk: low | medium | high
    notes_for_writer: string

human_review:
  required: boolean
  questions: [string]
  warnings: [string]
```

### 8.2 CVPlan Rules

- `section_order` must match the active profile policy.
- Skills must be included for a reason, not because they are generally impressive.
- Libraries such as pandas, YOLO, scikit-learn, OpenCV, NumPy, or similar are contextual skills. They should not appear in the skills section by inertia.
- Such libraries may appear only when:
  - the JD explicitly asks for them; or
  - they are central to a selected project and the plan explains why they matter for the role.
- A project should be omitted if it does not strengthen the role narrative.
- If a bullet has `inflation_risk: high`, it requires human approval before drafting.

## 9. Contract 4: DraftBulletSet

`DraftBulletSet` is the structured return contract for bullet prose generated by an external agent.

### 9.1 Required Fields

```yaml
draft_bullets:
  - source_id: string
    target_section: projects | experience
    text: string
    evidence_refs: [string]
    used_claims: [string]
    used_tools: [string]
    needs_review: boolean
    review_notes: [string]
    language: en | es | null
```

### 9.2 DraftBulletSet Rules

- Every draft bullet must map to one `CVPlan.bullet_specs` item.
- Evidence references must come from the matching plan spec.
- Used claims must be approved by the matching plan spec.
- Used tools must be allowed by the plan or by the matching bullet spec.
- Blocked skills and disallowed contextual project tools must not appear in bullet text.
- Weak opening verbs and first-person wording are blocked.
- `needs_review: true` must produce human review status, not silent pass.

## 10. Contract 5: DraftCV

`DraftCV` is the renderer-ready structured CV content assembled after bullet validation.

### 10.1 Required Fields

```yaml
company: string
role_title: string
target_language: en | es
template_style: harvard
section_order: [string]
include_summary: false
include_target_role: false

candidate:
  full_name: string
  location: string
  email: string
  phone: string
  linkedin: string | null
  github: string | null
  portfolio: string | null

education:
  - education_id: string
    institution: string
    program: string
    location: string
    start_date: string
    expected_end_date: string | null
    status: string
    evidence_refs: [string]

projects:
  - project_id: string
    name: string
    context: academic | personal | professional | portfolio
    team_context: string | null
    bullets: [string]
    evidence_refs: [string]

experience:
  - experience_id: string
    organization: string
    role: string
    location: string
    start_date: string
    end_date: string
    depth: full | reduced | mention_only
    bullets: [string]
    evidence_refs: [string]

skill_groups:
  - category: string
    skills: [string]

languages:
  - name: string
    level: string
```

### 10.2 DraftCV Rules

- `DraftCV` must be assembled deterministically from `ProfileData`, `CVPlan`, and validated `DraftBulletSet`.
- It must preserve profile/plan section order.
- It must include only projects selected by `CVPlan`.
- It must include only experience selected by `CVPlan`.
- It must include only skills from `CVPlan.included_skills`.
- Bullet text must match validated `DraftBulletSet` text.
- `DraftCV` is not LaTeX and should not contain renderer-specific layout code.

## 11. Contract 6: LaTeXDocument

`LaTeXDocument` is the intermediate `.tex` artifact rendered from validated `DraftCV`.

### 11.1 Required Properties

- fixed Harvard-style template;
- no unresolved template placeholders;
- valid basic LaTeX document structure;
- balanced braces under the project validator's basic check;
- expected `DraftCV` content present;
- escaped user/profile text.

### 11.2 LaTeXDocument Rules

- The renderer fills template slots; it does not invent layout.
- The LLM must not write raw LaTeX.
- The `.tex` artifact must be validated before PDF compilation.
- PDF compilation is a later deterministic build step.

## 12. Contract 7: ValidationReport

`ValidationReport` is produced after drafting and before export.

### 12.1 Required Fields

```yaml
status: pass | needs_human_review | blocked

hard_checks:
  - id: string
    status: pass | fail
    message: string
    affected_section: string | null

soft_checks:
  - id: string
    status: pass | warning | fail
    score: number | null
    message: string
    affected_text: string | null

evidence_checks:
  - claim: string
    status: supported | unsupported | ambiguous
    evidence_refs: [string]
    message: string

skills_checks:
  included_skills: [string]
  omitted_skills: [string]
  blocked_skills: [string]
  warnings: [string]

template_checks:
  template_style: harvard
  section_order_valid: boolean
  section_order_matches_profile_policy: boolean
  summary_absent: boolean
  target_role_absent: boolean

human_review:
  required: boolean
  reasons: [string]
  suggested_fixes: [string]
```

### 12.2 Hard Checks

Hard checks should be deterministic where possible:

- the CV plan section order matches the active profile policy;
- no visible target role unless explicitly allowed;
- no generic summary unless explicitly allowed;
- no blocked skills in the skills section;
- no unsupported skill in the skills section;
- no forbidden project claim;
- no personal data such as age, national ID, exact address, or marital status;
- final output uses the selected template style;
- every major bullet maps to evidence or approved profile data.

### 12.3 Soft Checks

Soft checks may use an LLM judge with a rubric:

- recruiter clarity;
- technical defensibility;
- bullet specificity;
- balance between readable purpose and technical depth;
- tone: sober, not inflated;
- JD alignment without keyword stuffing;
- whether the CV over-explains frameworks or libraries.

Soft checks can trigger `needs_human_review`, but they should not silently rewrite the CV without approval.

## 10. Policy Rules

### 10.1 Section Policy

Default section order:

1. Education
2. Academic & Technical Projects
3. Experience
4. Technical Skills
5. Languages

The system may rename the projects section to `Academic Projects` when all selected projects are academic.

### 10.2 Skills Policy

Skills are divided into:

- `core_profile`: broadly defensible and often useful;
- `track_relevant`: relevant depending on target track;
- `jd_requested`: explicitly requested by the job description;
- `project_specific`: used in projects but not necessarily worth listing;
- `contextual`: include only when explicitly requested or justified.

Examples of contextual skills that should be included only when requested or justified:

- pandas;
- NumPy;
- scikit-learn;
- YOLO;
- OpenCV;
- matplotlib;
- seaborn;
- specific minor ML libraries.

These may appear in the skills section or inside a project bullet when they help explain evidence and are relevant to the job.

### 10.3 Bullet Policy

Strong bullets should include:

- action;
- what was built or done;
- method/tool;
- purpose;
- validation, result, or evidence;
- connection to the target role where natural.

Weak bullets include:

- tool lists without purpose;
- vague claims such as "worked on AI";
- inflated ownership;
- unexplained technical jargon;
- claims not tied to evidence.

### 10.4 Human Review Policy

Human review is required when:

- a selected skill is not explicitly requested by the JD and could be noise;
- a bullet has medium or high inflation risk;
- the model proposes a claim not found in ProfileData;
- a project is reframed outside its allowed claims;
- the system cannot decide between two tracks;
- soft checks disagree with hard checks;
- final CV deviates from the expected template.

## 11. Validation Strategy

The project should use three validation layers:

1. Schema validation.
   Pydantic or JSON Schema validates structured outputs.

2. Deterministic validators.
   Python checks enforce section order, blocked skills, forbidden claims, and required evidence references.

3. LLM judge validators.
   Rubric-based checks evaluate recruiter clarity, technical depth, tone, and bullet quality.

No single layer is sufficient.

## 12. Repository Boundary

The public or remote repository should contain:

- source code;
- schemas;
- documentation;
- example fictitious profiles;
- example fictitious job descriptions;
- tests;
- templates.

The repository should not contain:

- real phone number or personal identifiers unless intentionally public;
- private job application history;
- credentials;
- API keys;
- OAuth tokens;
- private PDFs;
- non-public CV variants;
- personal vault data copied wholesale.

Personal candidate data should live in a profile pack stored in one of:

- a private local data directory ignored by git;
- an encrypted profile file;
- a private companion repository;
- manually provided runtime input.

## 13. Profile Packs

A profile pack is a candidate-specific private data bundle. The public repository provides the engine, schemas, validators, templates, and demo. The profile pack provides the candidate's evidence.

Suggested layout:

```text
data/private/<candidate_slug>/
├── profile.yaml
├── projects/
│   └── <project_id>.yaml
├── skills_policy.yaml
└── cv_policy.yaml
```

Profile packs should define:

- candidate basics;
- education;
- experience;
- projects;
- allowed and forbidden claims;
- evidence references;
- skills and display policies;
- preferred CV section order;
- template preferences;
- local recruiter-market preferences.

The engine must treat each profile pack as an instance of the system, not as a global product assumption.

## 14. MVP Acceptance Criteria

The MVP is acceptable when it can:

- load a sample ProfileData object;
- parse or accept a pasted JD;
- produce a JDAnalysis object;
- produce a CVPlan object;
- show the CVPlan for human approval;
- draft a CV from the approved plan;
- produce a ValidationReport;
- block export on hard-check failures;
- render one Harvard-style CV output;
- pass a small evaluation set of at least five representative job descriptions.

## 15. Initial Evaluation Set

The first evaluation set should include:

1. ML / AI internship where contextual ML libraries are requested and should be included.
2. ML / AI internship where contextual ML libraries are not requested and should be omitted from Skills.
3. Embedded / validation role with Python and hardware evidence.
4. Data analytics role where dashboards and reporting matter.
5. Engineering support / manufacturing role where practical maintenance evidence matters.
6. Poor-fit role that should trigger caution or no-CV recommendation.
7. Role with strong C/C++ requirement to test honest gap handling.

Each evaluation case should define:

- expected track;
- expected included projects;
- expected omitted projects;
- expected included skills;
- forbidden skills;
- required warnings;
- expected section order;
- pass/fail criteria.

## 16. Open Questions

- Should the first renderer be LaTeX, Typst, DOCX, or Markdown-to-PDF?
- Should the first UI be CLI, TUI, local web app, or notebook-like workflow?
- Should real profile packs be stored locally as YAML or loaded from a private repo?
- Should the LLM provider be OpenAI, Anthropic, or provider-agnostic at the interface layer?
- What exact Harvard template should be treated as canonical?
- Should Spanish CVs be supported in MVP or after English CVs are stable?
- Should the system recommend "do not apply" when fit is weak?
- Should cover letters be part of MVP or a later module?

## 17. Design Decision Log

### DEC-001: Use a workflow, not a free autonomous agent

CV generation is a controlled editorial workflow. Autonomous behavior is limited to analysis and drafting inside explicit validation boundaries.

### DEC-002: Use YAML for human-editable policy, schemas for machine contracts

YAML is appropriate for editable preferences and policies. Pydantic or JSON Schema should enforce structured model outputs.

### DEC-003: Section order is profile-policy driven

The engine should not hardcode one universal section order. It should validate that each CV plan matches the active profile policy. A candidate can choose education-first, projects-first, or another order by policy.

### DEC-004: Skills must be justified

The skills section is not a technology inventory. Skills must be requested by the JD, central to the selected track, or strongly supported by selected evidence.

### DEC-005: Template is deterministic

The renderer owns layout. The LLM must not improvise visual structure.
