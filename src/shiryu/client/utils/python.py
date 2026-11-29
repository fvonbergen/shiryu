"""python module."""

import keyword
from typing import Final

from packaging.utils import canonicalize_name
from packaging.version import Version

from ...base.module import ProjectNameType

# PINNED: hatchling version (2026/11/29)
HATCHLING_VERSION: Final = Version("1.33.0")


def get_package_name_canonical(project_name: ProjectNameType) -> str:
    """Convert a project name into a valid Python package/import name.

    Args:
        project_name: Distribution name from `pyproject.toml`.

    Returns:
        Normalized lowercase name using underscores for Python imports.

    Raises:
        packaging.utils.InvalidName: If `project_name` is not a valid PEP 503 name.
        ValueError: If the resulting name is not a valid Python identifier.
    """
    module_name = canonicalize_name(project_name, validate=True).replace("-", "_")
    if not module_name.isidentifier() or keyword.iskeyword(module_name):
        msg = f"Invalid Python identifier {module_name!r} from {project_name!r}"
        raise ValueError(msg)
    return module_name


# https://www.python.org/download/releases/early/
__LATEST_PYTHON_0_VERSION: Final = Version("0.9")
# https://www.python.org/download/releases/
__LATEST_PYTHON_1_VERSION: Final = Version("1.6")
# https://peps.python.org/pep-0361/
# https://devguide.python.org/versions/#full-chart
# EOL:
# - 2.7: 2020-01-01
# - 3.10: 2026-10-01
__LATEST_PYTHON_2_VERSION: Final = Version("2.7")
# PINNED: latest python 3.x version (2026/11/29)
__LATEST_PYTHON_3_VERSION: Final = Version("3.15")
# __LATEST_PYTHON_4_VERSION: Final = Version("4.0")


def python_supported_versions(
    python_lower_bound_version: Version,
) -> frozenset[Version]:
    """Return supported `major.minor` versions from the lower bound up.

    Args:
        python_lower_bound_version: Lowest supported Python version.

    Returns:
        Supported `major.minor` `Version` objects.

    Raises:
        KeyError: If a major version in the range is missing from the release map.
    """
    latest_by_major = {
        version.major: version
        for version in (
            __LATEST_PYTHON_0_VERSION,
            __LATEST_PYTHON_1_VERSION,
            __LATEST_PYTHON_2_VERSION,
            __LATEST_PYTHON_3_VERSION,
            # __LATEST_PYTHON_4_VERSION,
        )
    }

    max_major = max(latest_by_major)
    supported: set[Version] = set()

    for major in range(python_lower_bound_version.major, max_major + 1):
        upper_bound = latest_by_major[major]
        start_minor = (
            python_lower_bound_version.minor
            if major == python_lower_bound_version.major
            else 0
        )
        for minor in range(start_minor, upper_bound.minor + 1):
            supported.add(Version(f"{major}.{minor}"))

    return frozenset(supported)
