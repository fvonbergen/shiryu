"""test_python module."""

import pytest
from packaging.utils import InvalidName
from packaging.version import Version

from shiryu.client.utils.python import (
    get_package_name_canonical,
    python_supported_versions,
)


@pytest.mark.parametrize(
    ("project_name", "expected"),
    [
        ("My-Cool_Package", "my_cool_package"),
        ("simple", "simple"),
        ("a..b--c", "a_b_c"),
    ],
)
def test_get_package_name_canonical(project_name: str, expected: str) -> None:
    """Verify valid project names normalize to lowercase underscore package names.

    Args:
        project_name: Input project name to normalize.
        expected: Expected canonical Python package name.
    """
    assert get_package_name_canonical(project_name) == expected


@pytest.mark.parametrize("project_name", ["", "-leading", "trailing-"])
def test_get_package_name_canonical_invalid_pep503(project_name: str) -> None:
    """Verify invalid PEP 503 project names raise InvalidName.

    Args:
        project_name: Invalid PEP 503 distribution name.
    """
    with pytest.raises(InvalidName):
        get_package_name_canonical(project_name)


@pytest.mark.parametrize("keyword_name", ["class", "return", "for"])
def test_get_package_name_canonical_keyword_raises(keyword_name: str) -> None:
    """Verify Python keywords raise ValueError.

    Args:
        keyword_name: Reserved Python keyword used as project name.
    """
    with pytest.raises(ValueError, match="Invalid Python identifier"):
        get_package_name_canonical(keyword_name)


def test_python_supported_versions_single_major() -> None:
    """Verify versions within the latest major series up to the pinned minor."""
    versions = python_supported_versions(Version("3.13"))

    assert versions == frozenset({Version("3.13"), Version("3.14"), Version("3.15")})


def test_python_supported_versions_across_majors() -> None:
    """Verify versions span across major series when lower bound is earlier."""
    versions = python_supported_versions(Version("2.6"))

    assert Version("2.6") in versions
    assert Version("2.7") in versions
    assert Version("3.0") in versions
    assert Version("3.15") in versions


def test_python_supported_versions_above_max_major() -> None:
    """Verify an above-range major version returns an empty frozenset."""
    assert python_supported_versions(Version("5.0")) == frozenset()
