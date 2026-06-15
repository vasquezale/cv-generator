# Demo Workflow

This demo uses fictional data to show how the CV Generator workflow should behave.

The demo is intentionally not tied to any real candidate. It exists so a new user, teammate, or coding agent can understand the expected shape of a profile pack and CV plan before using private data.

## Files

- `fictional_jd.md` contains a small job description.
- `../data/examples/fictional_profile.yaml` contains the fictional candidate profile.
- `../data/examples/fictional_cv_plan.yaml` contains a valid CV plan for that profile.

## Expected Behavior

The validator should:

- accept the candidate's configured section order;
- allow skills supported by evidence;
- keep contextual libraries out of the skills section unless requested or justified;
- require evidence references for bullets;
- block plans that deviate from the profile policy.

## How Agents Should Use This Demo

An agent helping a new candidate should:

1. Read this demo.
2. Copy templates from `templates/` into `data/private/<candidate_slug>/`.
3. Interview the candidate for evidence.
4. Fill profile and project files.
5. Run validators.
6. Ask for human review where evidence is missing or claims are risky.
