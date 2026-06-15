"""Helpers for extracting expected contact links from CV contracts."""

from __future__ import annotations

from cv_generator.schemas import DraftCV


def expected_candidate_links(draft_cv: DraftCV) -> list[str]:
    """Return candidate URLs that should be embedded in the rendered PDF."""
    return [
        link
        for link in [
            draft_cv.candidate.linkedin,
            draft_cv.candidate.portfolio,
            draft_cv.candidate.github,
        ]
        if link and link.startswith(("http://", "https://"))
    ]
