"""utils module."""

import re
from enum import StrEnum, unique

from packaging.utils import canonicalize_name

from ...sdk.common.module import ProjectNameType

_PACKAGE_SANITIZER_PATTERN = re.compile(r"[-_.]+")


@unique
class SystemPrompts(StrEnum):
    """System prompt identifiers."""

    DOCUMENT_AUDITOR = "auditor"
    DOCUMENT_AUDITOR_AGENT = "auditor_agent"
    COMMIT_AUDITOR = "commit_audit"
    COMMIT_AUDITOR_AGENT = "commit_audit_agent"


def get_package_name_canonical(project_name: ProjectNameType) -> str:
    """Map a PyPI project name to its local path and import name.

    This function bridges the gap between two different Python packaging standards:
    1. PEP 503/508 distribution naming (which normalizes names using dashes).
    2. PEP 8/Python syntax rules (which require underscores for local imports/folders).

    Args:
        project_name: Project name as defined in a `pyproject.toml` file (e.g. "No-Project.Name").

    Returns:
        A sanitized, lowercase string to use as a Python package directory or import statement (e.g.
        "no_project_name").
    """
    # Canonicalize per PEP 503 (lowercases and forces standard dash formatting)
    dist_name_canonical = canonicalize_name(project_name)
    # Convert dashes and periods to underscores to satisfy Python import syntax
    return _PACKAGE_SANITIZER_PATTERN.sub("_", dist_name_canonical)
