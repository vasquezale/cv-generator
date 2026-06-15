"""Shared CLI test helpers."""

from pathlib import Path


def propose_plan_with_aliases_args(output_path: Path | None = None) -> list[str]:
    """Return CLI args for proposing the demo plan with aliases."""
    args = [
        "propose-plan",
        "data/examples/fictional_profile.yaml",
        "data/examples/fictional_jd_analysis.yaml",
        "--aliases",
        "config/alignment_aliases.yaml",
    ]
    if output_path is not None:
        args.extend(["--output", str(output_path)])
    return args
