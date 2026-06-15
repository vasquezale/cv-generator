# Prompt: Build Application Package

You are finishing a CV Generator package for one candidate and one job.

Before building, run:

```bash
cvgen check-pack data/private/<package> --bullet-policy config/bullet_policy.yaml
```

If `cv_plan.yaml` requires review, run:

```bash
cvgen approve-plan data/private/<package> --reviewed-by "<human name>"
```

Only build after profile, JD analysis, plan, and draft bullets are valid:

```bash
cvgen build-pack data/private/<package> --bullet-policy config/bullet_policy.yaml
```

If XeLaTeX is not on `PATH`, pass the local executable:

```bash
cvgen build-pack data/private/<package> \
  --bullet-policy config/bullet_policy.yaml \
  --xelatex /Library/TeX/texbin/xelatex
```

Definition of done:

- `draft_cv.yaml` exists;
- `cv.tex` exists;
- `cv.pdf` exists;
- `validation_report.yaml` exists;
- `cvgen check-pack ...` has no failures;
- a human visually reviewed the PDF.
