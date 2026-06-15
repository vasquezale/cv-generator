# Prompt: Fix Validation Errors

You are repairing a CV Generator package after a validator failed.

Read first:

1. `AGENTS.md`
2. the command that failed;
3. the full validation output;
4. the relevant YAML files.

Task:

- Identify the exact contract that failed.
- Make the smallest safe edit.
- Preserve candidate facts and approved decisions.
- Re-run the same command.
- Continue until the command passes or until human input is required.

Do not:

- silence validators by deleting evidence, warnings, or requirements;
- set `human_review_required: false` to bypass approval;
- remove blocked skills just because they look bad;
- add unsupported claims to fix a bullet;
- change the LaTeX template unless the failing command is specifically about
  rendering or layout.

Stop and ask the human when:

- a fact is ambiguous;
- a warning needs acceptance;
- a claim, date, metric, tool, or ownership scope would change;
- the validator is correct but the candidate wants a different policy.
