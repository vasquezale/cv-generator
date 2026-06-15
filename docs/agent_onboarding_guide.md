# Agent Onboarding Guide

Use this guide when an external agent helps a new candidate create a private
profile pack for CV Generator.

The agent may organize evidence and draft YAML. The agent must not invent
experience, tools, metrics, dates, employers, degrees, certifications, links, or
outcomes.

## Inputs To Request From The Candidate

- Current CV or resume, if available.
- Target country or recruiting context.
- Public links that are safe to show.
- Education history and expected graduation dates.
- Work, internship, tutoring, assistantship, volunteering, or project experience.
- Repositories, demos, PDFs, transcripts, certificates, or other evidence refs.
- Preferred section order and maximum page count.
- Example CVs or layout preferences.

## Output Folder

Create a private folder using the public template:

```text
data/private/<candidate_slug>_<company>_<role>/
├── profile.yaml
├── jd_analysis.yaml
├── cv_plan.yaml
├── draft_bullets.yaml
├── draft_cv.yaml
├── cv.tex
├── cv.pdf
└── validation_report.yaml
```

Start by copying:

```text
templates/profile_pack_template/
```

Or use the CLI shortcut:

```bash
cvgen init-pack <package_name>
```

## ProfileData Rules

- Keep facts separate from wording.
- Every project needs `allowed_claims`, `forbidden_claims`, `evidence_refs`, and
  `skills_used`.
- Use `display_title`, `display_context`, `display_tools`, and `display_date` for
  CV presentation preferences instead of changing internal IDs.
- Use `display_policy: contextual` for tools that should appear only when the JD
  asks for them or a selected project makes them central.
- If a claim is uncertain, do not include it as an allowed claim. Put it in notes
  for human review outside the final schema.

## JDAnalysis Rules

- Preserve extracted JD text before interpretation.
- Separate explicit JD requirements from inferred fit.
- Add `source_spans` for important requirements.
- Do not infer tools just because they are common in the field.

## CVPlan Rules

- Select only projects and skills that can be defended with evidence.
- Put unsupported JD skills in `blocked_skills`.
- Use `warnings` for gaps, alias matches, unsupported role context, and inflation
  risk.
- If `human_review_required: true`, add an `approval` object only after a human
  reviews selected projects, blocked skills, warnings, and bullet specs.
- `approval.decision: approved` records review; it does not weaken validators.

## DraftBullet Rules

Each drafted bullet must include:

```yaml
bullet_id: "project_main"
source_id: "proj_example"
target_section: "projects"
text: "Built ..."
evidence_refs:
  - "repo:example"
used_claims:
  - "Approved source claim from the matching bullet spec."
used_tools:
  - "Python"
needs_review: false
review_notes: []
language: en
```

Project bullets with approved `source_claims` must declare `used_claims`.
Experience bullets may be fixed by the candidate, but should still remain
evidence-backed.

## Validation Commands

Run these from the repository root:

```bash
cvgen check-pack data/private/<package> --bullet-policy config/bullet_policy.yaml
cvgen approve-plan data/private/<package> --reviewed-by "<name>"
cvgen build-pack data/private/<package> --bullet-policy config/bullet_policy.yaml
```

Use the longer commands below when debugging a specific stage:

```bash
cvgen validate-profile data/private/<package>/profile.yaml
cvgen validate-jd-analysis data/private/<package>/jd_analysis.yaml
cvgen validate-plan data/private/<package>/profile.yaml data/private/<package>/cv_plan.yaml --bullet-policy config/bullet_policy.yaml
cvgen validate-draft-bullets data/private/<package>/profile.yaml data/private/<package>/cv_plan.yaml data/private/<package>/draft_bullets.yaml --bullet-policy config/bullet_policy.yaml
cvgen assemble-draft-cv data/private/<package>/profile.yaml data/private/<package>/cv_plan.yaml data/private/<package>/draft_bullets.yaml --bullet-policy config/bullet_policy.yaml --output data/private/<package>/draft_cv.yaml
cvgen validate-draft-cv data/private/<package>/profile.yaml data/private/<package>/cv_plan.yaml data/private/<package>/draft_cv.yaml --draft-bullets data/private/<package>/draft_bullets.yaml
cvgen render-latex data/private/<package>/draft_cv.yaml --output data/private/<package>/cv.tex
cvgen validate-latex data/private/<package>/cv.tex --draft-cv data/private/<package>/draft_cv.yaml
cvgen compile-pdf data/private/<package>/cv.tex --draft-cv data/private/<package>/draft_cv.yaml --max-pages 2
cvgen validate-package data/private/<package> --bullet-policy config/bullet_policy.yaml --compile-pdf --output data/private/<package>/validation_report.yaml
```

## Final Human Review

The PDF validator checks basic delivery readiness: compilation, page count,
extractable text, and embedded links. It does not replace visual review for
spacing, readability, line breaks, or recruiter fit.
