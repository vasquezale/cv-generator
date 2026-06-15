"""Conventional file paths for a CV Generator profile pack."""

from __future__ import annotations

from pathlib import Path


class ProfilePackPaths:
    """Resolve conventional artifact paths inside a profile pack directory."""

    def __init__(self, package_dir: Path) -> None:
        self.package_dir = package_dir

    @property
    def profile(self) -> Path:
        return self.package_dir / "profile.yaml"

    @property
    def jd_analysis(self) -> Path:
        return self.package_dir / "jd_analysis.yaml"

    @property
    def cv_plan(self) -> Path:
        return self.package_dir / "cv_plan.yaml"

    @property
    def draft_bullets(self) -> Path:
        return self.package_dir / "draft_bullets.yaml"

    @property
    def draft_cv(self) -> Path:
        return self.package_dir / "draft_cv.yaml"

    @property
    def tex(self) -> Path:
        return self.package_dir / "cv.tex"

    @property
    def pdf(self) -> Path:
        return self.package_dir / "cv.pdf"

    @property
    def validation_report(self) -> Path:
        return self.package_dir / "validation_report.yaml"
