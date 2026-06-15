# Profile Onboarding Guide

This guide helps a candidate or agent create a private profile pack for CV generation.

The goal is to collect evidence, not to write impressive claims too early.

## Output

Create a private folder:

```text
data/private/<candidate_slug>/
├── profile.yaml
├── projects/
│   └── <project_id>.yaml
├── skills_policy.yaml
└── cv_policy.yaml
```

Use the files in `templates/` as starting points.

## Interview Questions

### Candidate Basics

- What name and contact information should appear on CVs?
- Which links are safe to show publicly?
- Which country or local recruiting context should the CV target?

### Education

- What is your current or completed program?
- What is the expected graduation date?
- Are there courses that are especially relevant to target roles?

### Experience

- What work, internship, tutoring, volunteering, or assistantship experience can be defended?
- What did you actually do?
- What tools, processes, or deliverables were involved?
- What should not be overstated?

### Projects

For each project:

- What was the project's purpose?
- Was it academic, personal, portfolio, or professional?
- Was it individual or team-based?
- What can you personally explain in an interview?
- What tools or methods were actually used?
- What was validated, measured, reviewed, or delivered?
- What claims are safe?
- What claims are forbidden?

### Skills

- Which skills are broadly defensible?
- Which skills are only basic familiarity?
- Which tools should not appear unless the job description asks for them?
- Which skills should appear only when the job description or project evidence justifies them?

### CV Policy

- What section order does the candidate prefer?
- Should summaries be disabled by default?
- Should target roles be hidden by default?
- Is a one-page CV required, or are two pages acceptable?
- Which template style is canonical?

## Agent Rules

- Do not invent evidence.
- Mark uncertain claims as uncertain.
- Prefer conservative wording when ownership is unclear.
- Do not downgrade team projects by default, but do not overstate individual authorship.
- Separate project value from personal contribution.
- Keep private profile data out of git unless intentionally sanitized.
