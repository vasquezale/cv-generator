# Agent Workflow

This guide explains how a CLI agent should help a candidate create a CV package
without turning the project into a free-form resume writer.

## Mental Model

The workflow separates facts, planning, writing, rendering, and delivery.

```text
candidate interview -> profile.yaml
job description -> jd_analysis.yaml
profile + JD -> cv_plan.yaml
approved plan -> draft_bullets.yaml
validated drafts -> draft_cv.yaml
DraftCV -> cv.tex -> cv.pdf
```

The agent may help with interviews and drafts. The deterministic Python code
owns validation, assembly, rendering, PDF compilation, and package checks.

## Start A Package

From the repository root:

```bash
cvgen init-pack <candidate_or_application_slug>
```

This creates:

```text
data/private/<package>/
├── README.md
├── profile.yaml
├── jd_analysis.yaml
├── cv_plan.yaml
└── draft_bullets.yaml
```

Real data belongs in `data/private/`, which is ignored by git.

## Build The Candidate Profile

Use `prompts/interview_candidate.md` to interview the candidate. Then use
`prompts/create_profile_pack.md` to draft `profile.yaml`.

Rules:

- Facts and wording are different. Store facts in `profile.yaml`; leave final CV
  phrasing to the later bullet stage.
- Every project needs evidence references.
- Claims must be allowed explicitly before they can appear in bullets.
- Uncertain claims belong in notes outside the final schema until the candidate
  confirms them.

Check progress often:

```bash
cvgen check-pack data/private/<package> --bullet-policy config/bullet_policy.yaml
```

`check-pack` is stage-aware. Missing later files are warnings. Broken existing
files are failures.

## Analyze The Job Description

Use `prompts/analyze_job_description.md` after extracting or reading the JD.

The JD analysis should separate:

- explicit requirements;
- nice-to-have requirements;
- responsibilities;
- tools explicitly mentioned;
- location/language constraints;
- fit signals and gaps;
- source spans that quote the JD.

Do not infer tools just because they are common in the field.

## Plan The CV

Use the deterministic planner:

```bash
cvgen propose-plan data/private/<package>/profile.yaml \
  data/private/<package>/jd_analysis.yaml \
  --aliases config/alignment_aliases.yaml \
  --output data/private/<package>/cv_plan.yaml
```

Review the result with the candidate:

- selected projects;
- omitted projects;
- included skills;
- blocked skills;
- warnings;
- bullet specs.

Approve only after a real human review:

```bash
cvgen approve-plan data/private/<package> --reviewed-by "<name>"
```

This writes an `approval:` object into `cv_plan.yaml`.

## Draft Bullets

Use:

```bash
cvgen export-bullet-task data/private/<package>/profile.yaml \
  data/private/<package>/jd_analysis.yaml \
  data/private/<package>/cv_plan.yaml \
  --bullet-policy config/bullet_policy.yaml \
  --output data/private/<package>/bullet_task.md
```

Paste the generated task into the chosen agent. The agent should return only
`DraftBulletSet` YAML unless the user asks for explanation.

Validate:

```bash
cvgen validate-draft-bullets data/private/<package>/profile.yaml \
  data/private/<package>/cv_plan.yaml \
  data/private/<package>/draft_bullets.yaml \
  --bullet-policy config/bullet_policy.yaml
```

## Build The CV

When the package has profile, JD analysis, approved plan, and valid bullets:

```bash
cvgen build-pack data/private/<package> --bullet-policy config/bullet_policy.yaml
```

This writes:

```text
draft_cv.yaml
cv.tex
cv.pdf
validation_report.yaml
```

If XeLaTeX is not on `PATH`, pass it explicitly:

```bash
cvgen build-pack data/private/<package> \
  --bullet-policy config/bullet_policy.yaml \
  --xelatex /Library/TeX/texbin/xelatex
```

## Common Failures

`CVPlan requires human review`

Review the plan and run `approve-plan`. Do not set `human_review_required: false`
just to pass the gate.

`Draft bullets must pass validation`

Use `prompts/fix_validation_errors.md`. Repair the YAML or bullet text while
preserving the approved plan and evidence.

`JD source quote was not found`

The `source_spans` quote does not match the extracted JD text. Fix the quote or
mark it as an inference only when that is truly what happened.

`PDF compilation failed`

Check that XeLaTeX is installed and reachable. This is an environment problem
unless LaTeX validation also failed.

## Final Human Review

The PDF validator is a sanity gate. It checks existence, page count, text
extraction, and links. It does not judge spacing, visual hierarchy, line breaks,
or whether the CV feels persuasive for the role.

Before sending the CV, a human should open `cv.pdf` and review:

- header links;
- section order;
- spacing and line breaks;
- bullets that feel too dense or vague;
- skills that look noisy for the job;
- claims that would be hard to defend in an interview.
