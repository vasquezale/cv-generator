# CV Generator

Controlled CV generation and validation workflow for tailored job applications.

This project is not a free-form AI resume writer. It is designed around explicit profile data, job-description analysis, CV planning, validation, and human approval before export.

## Current Status

Implementation prototype with an end-to-end delivery gate. The project can validate
profile/CV-plan contracts with fictional data, extract PDF job descriptions into a
structured `JDSource` YAML contract, validate a source-grounded `JDAnalysis`, export
external-agent bullet tasks, and validate returned `DraftBullet` YAML. It can assemble
and validate renderer-ready `DraftCV` YAML, render and validate an intermediate
Harvard-style `.tex` file, compile PDFs, validate basic PDF delivery checks, and
validate complete application-package folders.

## Core Idea

The repository contains the reusable engine. Each user brings a private profile pack.

```text
public repo
  engine + schemas + validators + demo + templates

private profile pack
  profile data + project evidence + personal CV policy + private outputs
```

This keeps the tool reusable for multiple candidates while avoiding hardcoded assumptions from one person's career context.

## Why Start With Fictional Data?

Fictional examples let the project test its rules without leaking personal data or overfitting the implementation to one real profile. If validators catch unjustified skills, unsupported claims, and bad section order on fictional cases, the same checks can protect real CV generation later.

## Design Principles

- Human decision, AI assistance.
- Evidence before wording.
- YAML policy is editable configuration, not enforcement by itself.
- Pydantic schemas define machine contracts.
- Python validators enforce hard rules.
- LLM judges may later evaluate qualitative criteria.
- Section order is profile-policy driven.
- The renderer owns layout; the LLM does not improvise formatting.
- PDF validation is a sanity gate, not a substitute for human visual review.

## Repository Layout

```text
cv_generator/
├── AGENTS.md               # Operating contract for CLI agents
├── demo/                   # End-to-end fictional demo
├── config/                 # Human-editable policies
├── data/
│   ├── examples/           # Fictional sample data committed to git
│   └── private/            # Real local profile data, gitignored
├── docs/
│   ├── product_spec.md
│   └── workflow_contract.md
├── prompts/                # Reusable prompts for external agents
├── src/cv_generator/       # Package source
├── templates/              # Profile-pack starter templates
└── tests/                  # Unit tests and eval fixtures
```

## Profile Packs

A profile pack is a candidate-specific data bundle. It should contain profile data, projects, skills policy, CV preferences, and evidence references. Real profile packs should not be committed unless they are intentionally public and sanitized.

Suggested private application-package layout:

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

Use `templates/profile_pack_template/` as the public, sanitized starting point.
For agent-assisted onboarding, follow `docs/agent_onboarding_guide.md`.

## Agent-Friendly Workflow

The recommended user-facing workflow is package-based:

```bash
cvgen init-pack <package_name>
cvgen check-pack data/private/<package_name> --bullet-policy config/bullet_policy.yaml
cvgen approve-plan data/private/<package_name> --reviewed-by "<name>"
cvgen build-pack data/private/<package_name> --bullet-policy config/bullet_policy.yaml
```

Use `AGENTS.md`, `docs/agent_workflow.md`, and the files in `prompts/` when a
CLI agent such as Gemini CLI, Codex, or Claude helps create a private profile
pack. The low-level commands below remain available for debugging individual
stages.

## Demo

The `demo/` folder shows how a fictional candidate profile, a fictional JD, and a fictional CV plan fit together. It exists so new users and agents can learn the workflow without touching private data.

## Development

Create a local development environment:

```bash
make install
```

Run tests:

```bash
make test
```

Run lint checks:

```bash
make lint
```

Run all current checks and validate the demo data:

```bash
make check
```

Run the optional real-PDF gate on machines with XeLaTeX installed:

```bash
make check-pdf XELATEX=/Library/TeX/texbin/xelatex
```

Validate the demo manually:

```bash
cvgen validate-profile data/examples/fictional_profile.yaml
cvgen validate-jd-analysis data/examples/fictional_jd_analysis.yaml
cvgen validate-plan data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml
cvgen validate-plan data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml --bullet-policy config/bullet_policy.yaml
cvgen validate-draft-bullets data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml data/examples/fictional_draft_bullets.yaml --bullet-policy config/bullet_policy.yaml
cvgen assemble-draft-cv data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml data/examples/fictional_draft_bullets.yaml --bullet-policy config/bullet_policy.yaml --output /private/tmp/cv_generator_fictional_draft_cv.yaml
cvgen validate-draft-cv data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml /private/tmp/cv_generator_fictional_draft_cv.yaml --draft-bullets data/examples/fictional_draft_bullets.yaml
cvgen render-latex /private/tmp/cv_generator_fictional_draft_cv.yaml --output /private/tmp/cv_generator_fictional_cv.tex
cvgen validate-latex /private/tmp/cv_generator_fictional_cv.tex --draft-cv /private/tmp/cv_generator_fictional_draft_cv.yaml
cvgen compile-pdf /private/tmp/cv_generator_fictional_cv.tex --draft-cv /private/tmp/cv_generator_fictional_draft_cv.yaml --max-pages 2
```

If the package is not installed in your shell, use `.venv/bin/cvgen`.

Extract a PDF job description into YAML:

```bash
cvgen extract-jd path/to/job_description.pdf
cvgen extract-jd path/to/job_description.pdf --output data/private/jds/job_description.yaml
```

Validate a JD analysis before using it for CV planning:

```bash
cvgen validate-jd-analysis data/examples/fictional_jd_analysis.yaml
```

Propose a deterministic CV plan from profile data and JD analysis:

```bash
cvgen propose-plan data/examples/fictional_profile.yaml data/examples/fictional_jd_analysis.yaml
cvgen propose-plan data/examples/fictional_profile.yaml data/examples/fictional_jd_analysis.yaml --output data/private/plans/company_role_cv_plan.yaml
cvgen propose-plan data/examples/fictional_profile.yaml data/examples/fictional_jd_analysis.yaml --aliases config/alignment_aliases.yaml
```

`config/alignment_aliases.yaml` contains human-reviewed equivalences such as
`dashboard reporting -> dashboarding`. These aliases reduce overly literal matching
without allowing the planner to invent unsupported skills.

Export a bullet-writing task for an external agent without using any API key:

```bash
cvgen export-bullet-task data/examples/fictional_profile.yaml data/examples/fictional_jd_analysis.yaml data/examples/fictional_cv_plan.yaml --bullet-policy config/bullet_policy.yaml --output /private/tmp/bullet_task.md
```

If a `CVPlan` has `human_review_required: true`, this command blocks by default.
After reviewing selected projects, blocked skills, warnings, and bullet specs, prefer
adding a durable approval artifact to the plan:

```yaml
approval:
  reviewed_by: "Reviewer Name"
  reviewed_at: "2026-06-14T21:00:00Z"
  decision: "approved"
  approved_warnings:
    - "Warning reviewed by a human."
  approval_notes: "Selected projects, blocked skills, warnings, and bullet specs reviewed."
```

For local experimentation, rerun with an explicit bypass:

```bash
cvgen export-bullet-task data/examples/fictional_profile.yaml data/examples/fictional_jd_analysis.yaml data/examples/fictional_cv_plan.yaml --bullet-policy config/bullet_policy.yaml --allow-unapproved --output /private/tmp/bullet_task.md
```

The generated Markdown can be pasted into Gemini CLI, Gemini web, ChatGPT, Claude,
Codex, or another agent. The core project remains API-free; generated text should
come back through validators before becoming a final CV.

Validate returned draft bullets from an external agent:

```bash
cvgen validate-draft-bullets data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml data/examples/fictional_draft_bullets.yaml --bullet-policy config/bullet_policy.yaml
```

The draft-bullet validator checks that generated text still maps to the approved
plan, evidence references, allowed claims, allowed tools, blocked skills, weak-verb
policy, and first-person wording rules.

Assemble validated content into renderer-ready DraftCV YAML:

```bash
cvgen assemble-draft-cv data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml data/examples/fictional_draft_bullets.yaml --bullet-policy config/bullet_policy.yaml --output /private/tmp/draft_cv.yaml
cvgen validate-draft-cv data/examples/fictional_profile.yaml data/examples/fictional_cv_plan.yaml /private/tmp/draft_cv.yaml --draft-bullets data/examples/fictional_draft_bullets.yaml
```

`DraftCV` is still structured data, not LaTeX.

Render validated `DraftCV` into an intermediate `.tex` file:

```bash
cvgen render-latex /private/tmp/draft_cv.yaml --output /private/tmp/cv.tex
cvgen validate-latex /private/tmp/cv.tex --draft-cv /private/tmp/draft_cv.yaml
```

The LaTeX renderer fills the Harvard-style template deterministically and escapes
profile text before inserting it into the document.

Compile the validated `.tex` file into PDF:

```bash
cvgen compile-pdf /private/tmp/cv.tex --draft-cv /private/tmp/draft_cv.yaml --max-pages 2
```

`compile-pdf` runs XeLaTeX and then checks that the generated PDF exists, opens
correctly, has extractable text, stays within the page limit, and contains the
expected candidate links when a `DraftCV` is provided.

Validate a complete application package folder:

```bash
cvgen validate-package data/private/company_role \
  --bullet-policy config/bullet_policy.yaml \
  --compile-pdf \
  --output data/private/company_role/validation_report.yaml
```

A package folder should contain:

```text
profile.yaml
jd_analysis.yaml
cv_plan.yaml
draft_bullets.yaml
draft_cv.yaml
cv.tex
cv.pdf
validation_report.yaml
```

`validate-package` runs the full delivery gate: required files, profile,
JDAnalysis, CVPlan, DraftBulletSet, DraftCV, LaTeX, PDF compilation, page count,
extractable text, and embedded links.

## LaTeX CV Style

The first visual target is a sober Harvard-style LaTeX CV. The project keeps this as a template contract instead of letting an LLM invent layout.

Relevant files:

- `docs/cv_style_guide.md`
- `docs/continuation_guide.md`
- `config/layout_policy.yaml`
- `config/bold_keyword_policy.yaml`
- `templates/latex/harvard_cv.tex`

The renderer fills template slots from validated `DraftCV`; it does not ask the
model to write raw LaTeX freely.

`config/layout_policy.yaml` is currently a synchronized reference for humans and
agents. The active rendering behavior still comes from `templates/latex/harvard_cv.tex`.
If those files disagree, the template is authoritative until policy-driven template
generation is implemented.

## Development Notes

Do not commit real personal profile data, API keys, OAuth tokens, generated private CVs, or job application history.
