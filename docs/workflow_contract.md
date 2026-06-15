# Workflow Contract

Status: Draft v0.1

This document defines the intended end-to-end workflow for CV Generator.

The product is designed around explicit artifacts. Each stage creates or validates a structured object before the next stage begins.

## End-To-End Flow

```text
Profile pack onboarding
        |
        v
ProfileData
        |
        +-----------------------+
                                |
JD PDF intake                   |
        |                       |
        v                       |
JDSource                        |
        |                       |
        v                       |
JDAnalysis                      |
        |                       |
        v                       |
CVPlan proposal <---------------+
        |
        v
Human review: plan approval
        |
        v
External-agent bullet drafting
        |
        v
DraftBullet validation
        |
        v
DraftCV
        |
        v
LaTeX render
        |
        v
PDF export
```

## Stage 1: Profile Pack Onboarding

Purpose: create candidate-owned profile data with evidence.

Input:

- candidate interview;
- existing CVs;
- project repositories;
- certificates or transcripts;
- user preferences.

Output:

- `profile.yaml`;
- project files;
- `skills_policy.yaml`;
- `cv_policy.yaml`.

Automation level:

- AI-assisted;
- human-approved.

Hard rule:

- The agent may organize and summarize evidence, but it must not invent claims.

## Stage 2: JD PDF Intake

Purpose: convert the job description PDF into an auditable source object.

Input:

- PDF file supplied by the user.

Output:

- `JDSource`.

Automation level:

- deterministic extraction;
- no LLM interpretation.

Required fields:

- source type;
- source path;
- original filename;
- SHA-256 hash;
- extracted text;
- page count;
- extraction timestamp;
- extraction warnings.

Hard rule:

- The system must preserve the extracted text before any analysis happens.

## Stage 3: JDAnalysis

Purpose: interpret the job description while preserving source traceability.

Input:

- `JDSource`.

Output:

- `JDAnalysis`.

Automation level:

- future LLM-assisted structured extraction;
- human review recommended for ambiguous JDs.

Required behavior:

- separate explicit JD facts from inferred fit;
- keep source spans for important requirements;
- do not invent tools or requirements not present in the JD.

## Stage 4: CVPlan Proposal

Purpose: decide what the CV should include before drafting final prose.

Input:

- `ProfileData`;
- `JDAnalysis`.

Output:

- `CVPlan`.

Automation level:

- future LLM-assisted;
- validators required;
- human approval required before drafting.

Required behavior:

- select projects;
- omit irrelevant projects;
- include skills only when justified;
- flag gaps and inflation risks.

## Stage 5: Human Review

Purpose: prevent automation from silently producing weak or inflated CVs.

Review points:

- selected track;
- selected projects;
- included skills;
- omitted skills;
- risky bullets;
- source warnings;
- validator warnings.

The system may offer a fast path only when all hard checks pass and no warnings exist.

Durable approval artifact:

```yaml
approval:
  reviewed_by: "Reviewer Name"
  reviewed_at: "2026-06-14T21:00:00Z"
  decision: "approved"
  approved_warnings:
    - "Role-specific platform context is not claimed as candidate experience."
  approval_notes: "Selected projects, blocked skills, warnings, and bullet specs reviewed."
```

Rules:

- if `CVPlan.human_review_required` is true, `approval.decision: approved` is the
  normal way to proceed;
- `--allow-unapproved` exists only as an explicit bypass for local experimentation;
- approval records what was reviewed, but it does not weaken validators.

## Stage 6: DraftBullet Validation

Purpose: validate prose returned by an external agent before it becomes CV content.

Input:

- approved `CVPlan`;
- `ProfileData`;
- `DraftBulletSet`.

Output:

- `ValidationReport`.

Automation level:

- deterministic validation;
- human review required for warnings.

Required behavior:

- every draft bullet must match a `CVPlan.bullet_specs` item;
- evidence references must come from the matching bullet spec;
- used claims must be allowed by the matching bullet spec;
- project bullets with source claims must declare `used_claims`;
- used tools must be allowed by the plan or the bullet spec;
- blocked skills and disallowed contextual tools must not appear in final bullet text;
- weak opening verbs and first-person wording are blocked.

Hard rule:

- agent-written bullet text must not move directly into the CV renderer.

## Stage 7: DraftCV

Purpose: convert the approved plan into final CV text.

Input:

- approved `CVPlan`;
- validated `DraftBulletSet`;
- `ProfileData`.

Output:

- `DraftCV`.

Automation level:

- deterministic assembly;
- validation required before render.

Required behavior:

- copy candidate/contact data from `ProfileData`;
- preserve `CVPlan.section_order`;
- include education from `ProfileData`;
- include only selected projects from `CVPlan`;
- include only included experience from `CVPlan`;
- copy project/experience bullets only from validated `DraftBulletSet`;
- include skills only from `CVPlan.included_skills`;
- include languages from `ProfileData`.

Hard rule:

- Draft text must remain traceable to approved plan items and evidence references.

## Stage 8: LaTeX Render

Purpose: render the approved draft into the canonical Harvard-style LaTeX template.

Input:

- `DraftCV`;
- LaTeX template.

Output:

- `.tex`.
- `ValidationReport`.

Automation level:

- deterministic render;
- deterministic basic validation.

Required behavior:

- fill fixed template placeholders;
- preserve `DraftCV.section_order`;
- escape LaTeX-sensitive profile text;
- fail validation if template placeholders remain unresolved;
- fail validation if basic document structure is missing;
- fail validation if required `DraftCV` content is missing.

Hard rule:

- The LLM must not invent raw LaTeX layout.

## Stage 9: PDF Export

Purpose: compile final CV PDF.

Input:

- `.tex`.

Output:

- `.pdf`.
- `ValidationReport`.

Automation level:

- deterministic build step;
- deterministic PDF sanity validation;
- final human visual review required before use.

Required behavior:

- run XeLaTeX or a configured compatible compiler;
- fail if the PDF does not exist or cannot be opened;
- fail if the PDF has no pages or exceeds the profile page limit;
- fail if the PDF has no extractable text;
- fail if expected candidate links are missing.

Boundary:

- PDF validation is a delivery sanity gate. It does not detect all visual layout
  problems such as awkward spacing, overfull content, clipped text, or weak visual
  hierarchy. Human visual review remains part of the workflow.

## Current Implementation Boundary

Currently implemented:

- profile and CV plan schemas;
- YAML loaders;
- profile validation;
- CV plan validation;
- CLI validation commands;
- LaTeX style guide and skeleton template;
- JD PDF intake to `JDSource`.
- JDAnalysis schema and validation.
- deterministic `ProfileData + JDAnalysis -> CVPlan` proposal.
- human-reviewed alignment aliases for deterministic matching.
- bullet policy validation and external-agent bullet task export.
- `DraftBulletSet` schema, YAML loader, CLI validation command, and negative tests.
- `DraftCV` schema, deterministic assembler, YAML loader, CLI validation command,
  and negative tests.
- Harvard-style LaTeX renderer from `DraftCV`, basic LaTeX validation, CLI render
  command, CLI validation command, and negative tests.
- PDF compilation with XeLaTeX, basic PDF validation, CLI `compile-pdf`, CLI
  `validate-package`, application-package validation reports, and tests.

Not implemented yet:

- LLM-based profile onboarding;
- JDAnalysis generation from `JDSource`;
- screenshot-based visual QA.
