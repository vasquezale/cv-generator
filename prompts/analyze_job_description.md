# Prompt: Analyze Job Description

You are converting one job description into `JDAnalysis` YAML for CV Generator.

Read first:

1. `AGENTS.md`
2. `docs/agent_workflow.md`
3. `templates/profile_pack_template/jd_analysis.yaml`

Task:

- Preserve the JD source text in `source.extracted_text` when available.
- Fill `job`, `classification`, `requirements`, `fit_signals`, and
  `source_spans`.
- Put explicit tools only in `tools_explicitly_mentioned`.
- Use source spans for important requirements and responsibilities.
- Mark `inference: true` only when the quote is not literal and the reasoning is
  necessary.

Do not:

- infer libraries or tools just because they are common for the role;
- rewrite the job description as marketing copy;
- hide gaps;
- modify candidate profile data.

After drafting, run:

```bash
cvgen validate-jd-analysis data/private/<package>/jd_analysis.yaml
cvgen check-pack data/private/<package> --bullet-policy config/bullet_policy.yaml
```

If validation fails, repair the JD analysis before proposing a CV plan.
