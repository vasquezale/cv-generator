"""Create editable private profile packs from the public template."""

from __future__ import annotations

import re
import shutil
from pathlib import Path


class PackageInitializationError(ValueError):
    """Raised when a profile pack cannot be initialized safely."""


_PACKAGE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


def initialize_profile_pack(
    package_name: str,
    *,
    destination_root: Path = Path("data/private"),
    template_dir: Path = Path("templates/profile_pack_template"),
) -> Path:
    """Copy the public profile-pack template into a private package directory."""
    _validate_package_name(package_name)
    if not template_dir.exists() or not template_dir.is_dir():
        raise PackageInitializationError(f"Profile pack template not found: {template_dir}.")

    destination = destination_root / package_name
    if destination.exists():
        raise PackageInitializationError(
            f"Profile pack already exists: {destination}. "
            "Choose a new name or move the existing package manually."
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(template_dir, destination)
    return destination


def _validate_package_name(package_name: str) -> None:
    if not _PACKAGE_NAME_PATTERN.fullmatch(package_name):
        raise PackageInitializationError(
            "Package name must start with a letter or number and may only contain "
            "letters, numbers, dots, underscores, and hyphens."
        )
