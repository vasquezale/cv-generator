# Prompt: Draft Bullets

You are drafting `DraftBulletSet` YAML from an approved CV Generator bullet task.

Read first:

1. `AGENTS.md`
2. `docs/agent_workflow.md`
3. the generated `bullet_task.md`
4. `config/bullet_policy.yaml`

Task:

- Return valid `DraftBulletSet` YAML.
- Draft only bullets requested by `bullet_specs`.
- Use clear action verbs.
- Balance recruiter readability with enough technical detail for a technical
  manager.
- Include `evidence_refs`, `used_claims`, `used_tools`, `needs_review`,
  `review_notes`, and `language`.
- Keep project bullets traceable to approved `source_claims`.

Do not:

- mention blocked skills;
- add tools not allowed by the plan or source claims;
- use vague verbs such as helped, contributed, supported, participated, added, or
  incorporated unless the bullet still states a concrete result;
- add metrics that are not evidenced;
- change section order, layout, or LaTeX.

After drafting, run:

```bash
cvgen validate-draft-bullets data/private/<package>/profile.yaml \
  data/private/<package>/cv_plan.yaml \
  data/private/<package>/draft_bullets.yaml \
  --bullet-policy config/bullet_policy.yaml
```

If validation returns warnings or failures, repair the YAML before continuing.
