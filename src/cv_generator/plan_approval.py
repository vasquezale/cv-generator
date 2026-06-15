"""Durable human-approval helpers for CVPlan files."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import yaml

from cv_generator.loaders import load_cv_plan
from cv_generator.schemas import CVPlan, PlanApproval


class PlanApprovalError(ValueError):
    """Raised when a CVPlan approval cannot be recorded safely."""


def summarize_plan_for_review(plan: CVPlan) -> str:
    """Return a compact human-readable summary of the plan approval surface."""
    lines = [
        f"Company: {plan.company}",
        f"Role: {plan.role_title}",
        f"Track: {plan.selected_track}",
        "Selected projects:",
    ]
    lines.extend(
        f"- {item.project_id}: {item.reason}" for item in plan.selected_projects
    )
    if not plan.selected_projects:
        lines.append("- none")

    lines.append("Included skills:")
    lines.extend(f"- {item.skill_id}: {item.reason}" for item in plan.included_skills)
    if not plan.included_skills:
        lines.append("- none")

    lines.append("Blocked skills:")
    lines.extend(f"- {item.skill_name}: {item.reason}" for item in plan.blocked_skills)
    if not plan.blocked_skills:
        lines.append("- none")

    lines.append("Warnings:")
    lines.extend(f"- {warning}" for warning in plan.warnings)
    if not plan.warnings:
        lines.append("- none")

    return "\n".join(lines)


def approve_plan_file(
    plan_path: Path,
    *,
    reviewed_by: str,
    approval_notes: str = "",
) -> CVPlan:
    """Write an approved PlanApproval artifact into a CVPlan YAML file."""
    if not reviewed_by.strip():
        raise PlanApprovalError("reviewed_by cannot be empty.")

    plan = load_cv_plan(plan_path)
    approved_plan = plan.model_copy(
        update={
            "approval": PlanApproval(
                reviewed_by=reviewed_by.strip(),
                reviewed_at=_utc_now(),
                decision="approved",
                approved_warnings=plan.warnings,
                approval_notes=approval_notes.strip(),
            )
        }
    )
    yaml_text = yaml.safe_dump(
        approved_plan.model_dump(mode="json"),
        sort_keys=False,
        allow_unicode=True,
    )
    plan_path.write_text(yaml_text, encoding="utf-8")
    return approved_plan


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
