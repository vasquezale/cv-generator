# Prompt: Create Profile Pack

You are creating `profile.yaml` for CV Generator.

Read first:

1. `AGENTS.md`
2. `docs/agent_workflow.md`
3. `templates/profile_pack_template/profile.yaml`
4. any candidate-provided notes or evidence

Task:

- Draft `ProfileData` YAML only.
- Keep the output valid against the project schema.
- Preserve the candidate's real facts.
- Use `display_*` fields for CV presentation preferences.
- Use `allowed_claims` and `forbidden_claims` for each project.
- Add `evidence_refs` for education, projects, skills, and experience when
  available.
- Use `display_policy: contextual` for tools that should appear only when the JD
  or selected project justifies them.

Do not:

- invent employers, dates, degrees, tools, metrics, or outcomes;
- convert uncertain statements into allowed claims;
- add every library the candidate has touched as a skill;
- write final CV bullets in `profile.yaml`.

After drafting, run:

```bash
cvgen validate-profile data/private/<package>/profile.yaml
cvgen check-pack data/private/<package> --bullet-policy config/bullet_policy.yaml
```

If validation fails, explain the smallest safe repair and apply it.
