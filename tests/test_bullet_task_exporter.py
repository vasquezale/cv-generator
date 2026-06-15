"""Tests for external-agent bullet task export."""

from pathlib import Path

import yaml

from cv_generator.bullet_task_exporter import export_bullet_task
from cv_generator.cv_planner import propose_cv_plan
from cv_generator.loaders import (
    load_alignment_aliases,
    load_bullet_policy,
    load_jd_analysis,
    load_profile_data,
)


def test_export_bullet_task_contains_policy_and_specs():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))
    aliases = load_alignment_aliases(Path("config/alignment_aliases.yaml"))
    policy = load_bullet_policy(Path("config/bullet_policy.yaml"))
    plan = propose_cv_plan(profile, analysis, aliases)

    task = export_bullet_task(profile, analysis, plan, policy)

    assert "# Bullet Writing Task" in task
    assert "forbidden_weak_verbs" in task
    assert "draft_bullets:" in task
    assert "bullet_id: example_bullet_id" in task
    assert "used_claims:" in task
    assert "used_tools:" in task
    assert "language: en" in task
    assert "source_claims" in task
    assert "dashboarding" in task
    assert "Do not invent tools" in task


def test_export_bullet_task_includes_explicit_plan_constraints():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))
    aliases = load_alignment_aliases(Path("config/alignment_aliases.yaml"))
    policy = load_bullet_policy(Path("config/bullet_policy.yaml"))
    plan = propose_cv_plan(profile, analysis, aliases)

    task = export_bullet_task(profile, analysis, plan, policy)

    assert "## Plan Constraints" in task
    assert "blocked_skills:" in task
    assert "- SQL" in task
    assert "- Power BI" in task
    assert "allowed_tools_for_bullets:" in task
    assert "- dashboarding" in task
    assert "disallowed_contextual_tools:" in task
    assert "- pandas" in task
    assert "Do not mention `blocked_skills`" in task


def test_export_bullet_task_sanitizes_contextual_tools_outside_disallowed_section():
    profile = load_profile_data(Path("data/examples/fictional_profile.yaml"))
    analysis = load_jd_analysis(Path("data/examples/fictional_jd_analysis.yaml"))
    aliases = load_alignment_aliases(Path("config/alignment_aliases.yaml"))
    policy = load_bullet_policy(Path("config/bullet_policy.yaml"))
    plan = propose_cv_plan(profile, analysis, aliases)

    task = export_bullet_task(profile, analysis, plan, policy)
    blocks = _yaml_blocks(task)
    constraints = blocks["Plan Constraints"]
    bullet_specs = blocks["Bullet Specs"]
    profile_evidence = blocks["Relevant Profile Evidence"]

    assert constraints["disallowed_contextual_tools"] == ["pandas"]
    assert "pandas" not in yaml.safe_dump(bullet_specs, sort_keys=False)
    assert "skills_allowed_for_this_plan" in profile_evidence[0]
    assert "pandas" not in profile_evidence[0]["skills_allowed_for_this_plan"]
    assert "pandas" in profile_evidence[0]["skills_not_allowed_for_this_plan"]


def _yaml_blocks(markdown: str) -> dict:
    blocks: dict[str, object] = {}
    current_heading = ""
    lines = markdown.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("## "):
            current_heading = line.removeprefix("## ")
        if line == "```yaml":
            yaml_lines: list[str] = []
            index += 1
            while index < len(lines) and lines[index] != "```":
                yaml_lines.append(lines[index])
                index += 1
            blocks[current_heading] = yaml.safe_load("\n".join(yaml_lines))
        index += 1
    return blocks
