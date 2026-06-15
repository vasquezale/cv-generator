# AGENTS.md - Agent contract for CV Generator

## Purpose

This repo is an API-free, evidence-first CV generation workflow. Agents may help
interview a candidate, draft YAML, analyze a job description, and repair
validation errors. Agents must not invent experience, dates, tools, metrics,
links, employers, degrees, certifications, or outcomes.

## Required Read Order

1. `README.md`
2. `docs/agent_workflow.md`
3. `docs/workflow_contract.md`
4. `docs/cv_style_guide.md`
5. `templates/profile_pack_template/README.md`
6. The active package under `data/private/<package>/`

## Operating Rules

- Keep real candidate data inside `data/private/`.
- Do not commit private profile packs, PDFs, DOCX files, credentials, emails, or
  personal phone numbers.
- Treat `ProfileData` as the candidate source of truth.
- Treat `JDAnalysis` as the structured interpretation of one job description.
- Treat `CVPlan` as a proposal that needs human approval when
  `human_review_required: true`.
- Treat `DraftBulletSet` as agent-written text that must pass validators before
  becoming a CV.
- Treat `DraftCV` and LaTeX as deterministic render artifacts.
- Do not bypass validation to make a CV build.
- Do not change the LaTeX template to solve a content problem.
- Do not add libraries or skills unless the JD asks for them or the profile has
  evidence and the selected project makes them relevant.

## Recommended Commands

Use the high-level package commands first:

```bash
cvgen init-pack <package_name>
cvgen check-pack data/private/<package_name> --bullet-policy config/bullet_policy.yaml
cvgen approve-plan data/private/<package_name> --reviewed-by "<name>"
cvgen build-pack data/private/<package_name> --bullet-policy config/bullet_policy.yaml
```

Use low-level commands only when debugging one stage.

## Human Gates

Ask the candidate before:

- adding or changing facts in `profile.yaml`;
- marking uncertain claims as allowed;
- approving `cv_plan.yaml`;
- accepting bullets that change scope, ownership, metrics, or tooling;
- treating a warning as acceptable;
- delivering a final PDF.

## Definition Of Done

A package is ready only when:

- `cvgen check-pack ...` has no failures;
- `cvgen build-pack ...` succeeds;
- `validation_report.yaml` exists;
- `cv.pdf` exists;
- a human has visually reviewed the PDF for spacing, line breaks, links, and fit.
