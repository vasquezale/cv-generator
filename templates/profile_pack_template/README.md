# Profile Pack Template

Copy this folder to `data/private/<candidate_slug>_<company>_<role>/` and replace
the fictional content with the candidate's real evidence.

This folder is intentionally public and sanitized. Do not put real phone numbers,
private PDFs, private repositories, transcripts, or application history here.

## Files

```text
profile.yaml
jd_analysis.yaml
cv_plan.yaml
draft_bullets.yaml
```

## Recommended Workflow

1. Fill `profile.yaml` with candidate-owned facts, evidence references, projects,
   skills, education, experience, links, and layout preferences.
2. Create `jd_analysis.yaml` from the job description. Preserve source spans for
   requirements and avoid inventing JD requirements.
3. Propose or edit `cv_plan.yaml`. Human-review selected projects, blocked skills,
   warnings, and bullet specs before drafting prose.
4. If `human_review_required: true`, add an `approval` object with
   `decision: approved` before exporting a bullet-writing task.
5. Ask an external agent to draft `draft_bullets.yaml`, then validate it before
   assembling or rendering the CV.

## Validation Commands

From the repository root:

```bash
cvgen validate-profile data/private/<package>/profile.yaml
cvgen validate-jd-analysis data/private/<package>/jd_analysis.yaml
cvgen validate-plan data/private/<package>/profile.yaml data/private/<package>/cv_plan.yaml --bullet-policy config/bullet_policy.yaml
cvgen validate-draft-bullets data/private/<package>/profile.yaml data/private/<package>/cv_plan.yaml data/private/<package>/draft_bullets.yaml --bullet-policy config/bullet_policy.yaml
```

After `draft_cv.yaml`, `cv.tex`, and `cv.pdf` exist:

```bash
cvgen validate-package data/private/<package> \
  --bullet-policy config/bullet_policy.yaml \
  --compile-pdf \
  --output data/private/<package>/validation_report.yaml
```

## Agent Boundary

Agents may help organize and draft, but they must not invent evidence, employers,
metrics, tools, degrees, dates, certifications, or outcomes. If a fact is unclear,
mark it for human review instead of guessing.
