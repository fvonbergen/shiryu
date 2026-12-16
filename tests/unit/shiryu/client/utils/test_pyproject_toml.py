"""test_pyproject_toml module."""

import tomllib
from pathlib import Path, PurePosixPath

import pytest
from packaging.version import Version
from tomlkit.exceptions import ParseError

from shiryu.base.module import ProjectAuthor, ProjectMetadata
from shiryu.base.utils.template import TemplateFile
from shiryu.client.context import DependencyGroups, DistributionPackage
from shiryu.client.modules.checker.module import Checker
from shiryu.client.utils.toml.pyproject import (
    ProjectClassifiers,
    PyProjectToml,
    _people_to_array,
)


def test_project_classifiers_order_and_independent_arrays(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep classifier order across Python majors and build independent arrays."""
    monkeypatch.setattr(
        "shiryu.client.utils.toml.pyproject.python_supported_versions",
        lambda _minimum: frozenset({Version("3.10"), Version("2.7"), Version("3.9")}),
    )
    classifiers = ProjectClassifiers(Version("2.7"))
    first = classifiers.to_array()
    second = classifiers.to_array()
    first.clear()
    assert second.unwrap() == [
        "Development Status :: 1 - Planning",
        "Framework :: Pytest",
        "Operating System :: OS Independent",
        "Programming Language :: Python",
        "Programming Language :: Python :: 2",
        "Programming Language :: Python :: 2.7",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Typing :: Typed",
    ]


def test_project_people_arrays_are_independent() -> None:
    """Build independent arrays, including when no authors are provided."""
    assert _people_to_array(frozenset()).unwrap() == []

    people = frozenset({ProjectAuthor(name="Author", email="author@example.com")})
    authors = _people_to_array(people)
    maintainers = _people_to_array(people)
    authors.clear()
    assert maintainers.unwrap() == [{"name": "Author", "email": "author@example.com"}]


def test_pyproject_toml_is_serialized_from_structured_data() -> None:
    """Verify generated project metadata is valid TOML and values are escaped."""
    project_name = 'project "name"'
    project_version = "0.1.0"
    authors = frozenset(
        {
            ProjectAuthor(name="name_2", email="name_2@mail.com"),
            ProjectAuthor(name="name_1", email='name"1@mail.com'),
        }
    )
    dependency_groups = DependencyGroups()
    dependency_groups.add(
        Checker,
        {
            DistributionPackage("ruff", Version("0.3.0"), Version("3.8")),
            DistributionPackage("ty", Version("0.1.0"), Version("3.10")),
        },
    )
    generated = PyProjectToml.build(
        ProjectMetadata(project_name, project_version, authors),
        TemplateFile(Path("README.md")),
        TemplateFile(Path("Apache-2.0"), output_file_name=PurePosixPath("LICENSE")),
        Version("3.10"),
        dependency_groups,
    )
    contents = generated.to_string()
    parsed = tomllib.loads(contents)
    assert (
        'authors = [\n    {name = "name_1", email = "name\\"1@mail.com"},' in contents
    )
    assert (
        'maintainers = [\n    {name = "name_1", email = "name\\"1@mail.com"},'
        in contents
    )

    assert parsed == {
        "project": {
            "name": project_name,
            "version": project_version,
            "description": "",
            "readme": "README.md",
            "license": "Apache-2.0",
            "license-files": ["LICENSE"],
            "authors": [
                {"name": "name_1", "email": 'name"1@mail.com'},
                {"name": "name_2", "email": "name_2@mail.com"},
            ],
            "maintainers": [
                {"name": "name_1", "email": 'name"1@mail.com'},
                {"name": "name_2", "email": "name_2@mail.com"},
            ],
            "keywords": [],
            "requires-python": ">=3.10",
            "classifiers": [
                "Development Status :: 1 - Planning",
                "Framework :: Pytest",
                "Operating System :: OS Independent",
                "Programming Language :: Python",
                "Programming Language :: Python :: 3",
                "Programming Language :: Python :: 3.10",
                "Programming Language :: Python :: 3.11",
                "Programming Language :: Python :: 3.12",
                "Programming Language :: Python :: 3.13",
                "Programming Language :: Python :: 3.14",
                "Programming Language :: Python :: 3.15",
                "Typing :: Typed",
            ],
            "dependencies": [],
            "urls": {},
        },
        "dependency-groups": {"checker": ["ruff>=0.3.0", "ty>=0.1.0"]},
        "build-system": {
            "requires": ["uv_build>=0.8.4,<0.14.0"],
            "build-backend": "uv_build",
        },
    }

    existing_contents = """\
[project]
name = "existing-name"
description = "Keep this description"
dependencies = ["requests>=2"]
dynamic = ["readme"]

[project.urls]
Homepage = "https://example.test"

[dependency-groups]
checker = ["pytest>=8", "ty>=0.0.1", "ruff>=0.3.0"]
custom = ["my-tool>=1"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.ruff]
line-length = 120
"""
    existing = PyProjectToml.from_string(existing_contents)
    existing.merge(generated)
    merged = tomllib.loads(existing.to_string())

    assert merged["project"]["name"] == "existing-name"
    assert merged["project"]["description"] == "Keep this description"
    assert merged["project"]["dependencies"] == ["requests>=2"]
    assert "readme" not in merged["project"]
    assert merged["project"]["urls"]["Homepage"] == "https://example.test"
    assert merged["dependency-groups"] == {
        "checker": [
            "pytest>=8",
            "ty>=0.0.1",
            "ruff>=0.3.0",
            "ty>=0.1.0",
        ],
        "custom": ["my-tool>=1"],
    }
    assert merged["build-system"] == {
        "requires": ["hatchling"],
        "build-backend": "hatchling.build",
    }
    expected_line_length = 120
    assert merged["tool"]["ruff"]["line-length"] == expected_line_length


@pytest.mark.parametrize(
    ("existing_requirement", "generated_requirement", "expected_requirements"),
    [
        ("ty>=0.0.108", "ty>=0.0.1a8", ["ty>=0.0.108"]),
        ("ruff>=0.16.0", "ruff>=0.1.2", ["ruff>=0.16.0"]),
        ("ty>=0.0.1a8", "ty>=0.0.108", ["ty>=0.0.1a8", "ty>=0.0.108"]),
        (
            "ruff>=0.16.0; python_version < '3.13'",
            "ruff>=0.1.2",
            ["ruff>=0.16.0; python_version < '3.13'", "ruff>=0.1.2"],
        ),
        (
            "pytest-xdist>=3",
            "pytest-xdist[psutil]>=1",
            ["pytest-xdist>=3", "pytest-xdist[psutil]>=1"],
        ),
        (
            "tool @ https://example.com/tool.whl",
            "tool>=1",
            ["tool @ https://example.com/tool.whl", "tool>=1"],
        ),
        ("ty>=1.0rc1", "ty>=0.1", ["ty>=1.0rc1", "ty>=0.1"]),
        (
            "tool @ https://example.com/a.whl",
            "tool @ https://example.com/b.whl",
            ["tool @ https://example.com/a.whl", "tool @ https://example.com/b.whl"],
        ),
    ],
)
def test_merge_pyproject_dependency_constraints(
    existing_requirement: str,
    generated_requirement: str,
    expected_requirements: list[str],
) -> None:
    """Avoid redundant requirements without dropping distinct constraints."""
    existing = f"[dependency-groups]\nchecker = [{existing_requirement!r}]\n"
    generated = f"[dependency-groups]\nchecker = [{generated_requirement!r}]\n"

    project = PyProjectToml.from_string(existing)
    generated_project = PyProjectToml.from_string(generated)
    project.merge(generated_project)
    merged = project.to_string()

    assert (
        tomllib.loads(merged)["dependency-groups"]["checker"] == expected_requirements
    )
    project.merge(generated_project)
    assert project.to_string() == merged


def test_project_metadata_from_pyproject_toml_uses_existing_values() -> None:
    """Read project metadata from TOML while retaining missing default values."""
    default_metadata = ProjectMetadata(
        "default-name",
        "0.0.0",
        frozenset({ProjectAuthor(name="Default Author", email="default@example.com")}),
    )
    existing_contents = """\
[project]
name = "existing-name"
authors = [{ name = "Existing Author" }]
"""

    metadata = PyProjectToml.from_string(existing_contents).project_metadata(
        default_metadata
    )

    assert metadata == ProjectMetadata(
        "existing-name",
        "0.0.0",
        frozenset({ProjectAuthor(name="Existing Author", email="default@example.com")}),
    )


def test_pyproject_document_retains_state_and_preserves_generated_input() -> None:
    """Keep comments and expose merged metadata without modifying the input document."""
    contents = '# Project name\n[project]\nname = "existing" # Keep this\n'
    project = PyProjectToml.from_string(contents)
    generated = PyProjectToml.from_string(
        '[project]\nname = "generated"\nversion = "1.2.3"\n'
    )
    generated_contents = generated.to_string()
    assert project.to_string() == contents

    project.merge(generated)
    assert "# Project name" in project.to_string()
    assert 'name = "existing" # Keep this' in project.to_string()
    assert project.project_metadata(
        ProjectMetadata("default", "0.0.0", frozenset())
    ) == (ProjectMetadata("existing", "1.2.3", frozenset()))
    assert generated.to_string() == generated_contents


def test_pyproject_document_rejects_invalid_toml() -> None:
    """Surface malformed TOML on construction."""
    with pytest.raises(ParseError):
        PyProjectToml.from_string("[project")


def test_pyproject_document_rejects_conflicting_project_table() -> None:
    """Keep the existing conflict error visible through the class API."""
    project = PyProjectToml.from_string('project = "invalid"\n')
    generated = PyProjectToml.from_string('[project]\nname = "generated"\n')

    with pytest.raises(ValueError, match="Incompatible TOML table at project"):
        project.merge(generated)
