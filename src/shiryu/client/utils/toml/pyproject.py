"""Helpers for generating, merging, and reading pyproject.toml files."""

import tomllib
from copy import deepcopy
from typing import Any, Self

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version
from tomlkit import array, comment, document, dumps, inline_table, parse, table
from tomlkit.items import Array, InlineTable, Table
from tomlkit.toml_document import TOMLDocument

from ....base.module import ProjectAuthor, ProjectAuthors, ProjectMetadata
from ....base.utils.template import TemplateFile
from ...context import DependencyGroups
from ..python import python_supported_versions
from .common import TOMLTable, add_toml_entry, merge_toml_table


class ProjectClassifiers:
    """Build project classifiers for the supported Python versions."""

    def __init__(self, requires_python: Version) -> None:
        """Store the minimum supported Python version.

        Args:
            requires_python: Minimum supported Python version.
        """
        self._requires_python = requires_python

    def to_array(self) -> Array:
        """Build a multiline TOML array of project classifiers.

        Returns:
            A TOML array containing the project classifiers.
        """
        classifiers = array().multiline(True)
        classifiers.extend(
            [
                "Development Status :: 1 - Planning",
                "Framework :: Pytest",
                "Operating System :: OS Independent",
                "Programming Language :: Python",
            ]
        )
        python_versions = python_supported_versions(self._requires_python)
        for major in sorted({version.major for version in python_versions}):
            classifiers.append(f"Programming Language :: Python :: {major}")
            classifiers.extend(
                f"Programming Language :: Python :: {version}"
                for version in sorted(python_versions)
                if version.major == major
            )
        classifiers.append("Typing :: Typed")
        return classifiers


def _people_to_array(authors: ProjectAuthors) -> Array:
    """Build a multiline TOML array of project authors.

    Args:
        authors: Project authors.

    Returns:
        An independent TOML array of inline author tables.
    """
    people = array().multiline(True)
    for author in sorted(authors, key=lambda author: author.name):
        person = inline_table()
        person.update({"name": author.name, "email": author.email})
        people.append(person)
    return people


def _build_project_urls() -> Table:
    """Build a normal TOML table with commented project URL examples.

    Returns:
        A TOML table containing the URL examples.
    """
    urls = table()
    for key in ("Homepage", "Repository", "Issues", "Changelog"):
        urls.add(comment(f'{key} = ""'))
    return urls


def _build_project_table(
    project_metadata: ProjectMetadata,
    readme_file: TemplateFile,
    license_file: TemplateFile,
    requires_python: Version,
) -> Table:
    """Build the generated [project] TOML table.

    Args:
        project_metadata: Project name, version, and authors.
        readme_file: Generated README file path.
        license_file: Generated license file path and SPDX identifier.
        requires_python: Minimum Python version required by the project.

    Returns:
        A standard TOML table containing the project configuration.
    """
    project = table()
    project.add("name", project_metadata.name)
    project.add("version", project_metadata.version)
    project.add("description", "")
    project.add("readme", str(readme_file.output_path))
    project.add("license", license_file.file_path.name)
    project.add("license-files", [str(license_file.output_path)])
    project.add("authors", _people_to_array(project_metadata.authors))
    project.add("maintainers", _people_to_array(project_metadata.authors))
    project.add("keywords", [])
    project.add("requires-python", f">={requires_python}")
    project.add(comment("NOTE: Match items below to [project].requires-python."))
    project.add("classifiers", ProjectClassifiers(requires_python).to_array())
    project.add("dependencies", [])
    project.add("urls", _build_project_urls())
    return project


def _build_dependency_groups(dependency_groups: DependencyGroups) -> Table:
    """Build the generated dependency-groups TOML table.

    Args:
        dependency_groups: SDK tool dependencies grouped by module.

    Returns:
        A standard TOML table with groups and sorted requirements.
    """
    result = table()
    for dependency_group in sorted(
        dependency_groups.as_specifiers, key=lambda group: group.name
    ):
        result.add(dependency_group.name, sorted(dependency_group.specifiers))
    return result


class PyProjectToml:
    """Represent a pyproject.toml document and its project-specific operations."""

    def __init__(self, toml_document: TOMLDocument) -> None:
        """Store the document to read and update.

        Args:
            toml_document: Parsed or newly generated TOML document.
        """
        self._document = toml_document

    @classmethod
    def from_string(cls, contents: str) -> Self:
        """Parse an existing project document.

        Args:
            contents: Existing `pyproject.toml` contents.

        Returns:
            A project document retaining its formatting and comments.
        """
        return cls(parse(contents))

    @staticmethod
    def __build_document(
        project_metadata: ProjectMetadata,
        readme_file: TemplateFile,
        license_file: TemplateFile,
        requires_python: Version,
        dependency_groups: DependencyGroups,
    ) -> TOMLDocument:
        """Build project TOML from structured metadata and SDK dependency groups.

        Args:
            project_metadata: Project name, version, and authors.
            readme_file: Generated README file path.
            license_file: Generated license file path and SPDX identifier.
            requires_python: Minimum Python version required by the project.
            dependency_groups: SDK tool dependencies grouped by module.

        Returns:
            Generated `pyproject.toml` document.
        """
        project = _build_project_table(
            project_metadata, readme_file, license_file, requires_python
        )
        dependency_group_table = _build_dependency_groups(dependency_groups)

        build_system = table()
        build_system.add("requires", ["uv_build>=0.8.4,<0.14.0"])
        build_system.add("build-backend", "uv_build")

        pyproject = document()
        pyproject.add("project", project)
        pyproject.add("dependency-groups", dependency_group_table)
        pyproject.add("build-system", build_system)
        return pyproject

    @classmethod
    def build(
        cls,
        project_metadata: ProjectMetadata,
        readme_file: TemplateFile,
        license_file: TemplateFile,
        requires_python: Version,
        dependency_groups: DependencyGroups,
    ) -> Self:
        """Build a project document from metadata and SDK dependency groups.

        Args:
            project_metadata: Project name, version, and authors.
            readme_file: Generated README file path.
            license_file: Generated license file path and SPDX identifier.
            requires_python: Minimum Python version required by the project.
            dependency_groups: SDK tool dependencies grouped by module.

        Returns:
            A newly generated project document.
        """
        return cls(
            cls.__build_document(
                project_metadata,
                readme_file,
                license_file,
                requires_python,
                dependency_groups,
            )
        )

    @staticmethod
    def __requirement_covers(existing: Requirement, generated: Requirement) -> bool:
        """Determine whether an existing requirement covers a generated requirement.

        Args:
            existing: Existing PEP 508 dependency requirement.
            generated: Generated PEP 508 dependency requirement.

        Returns:
            Whether the existing requirement makes the generated one redundant.
        """
        if existing == generated:
            return True
        if (
            canonicalize_name(existing.name) != canonicalize_name(generated.name)
            or {canonicalize_name(extra) for extra in existing.extras}
            != {canonicalize_name(extra) for extra in generated.extras}
            or existing.marker != generated.marker
            or existing.url is not None
            or generated.url is not None
            or (existing.specifier.prereleases and not generated.specifier.prereleases)
        ):
            return False

        generated_specifiers = list(generated.specifier)
        if len(generated_specifiers) != 1 or generated_specifiers[0].operator != ">=":
            return False
        minimum = Version(generated_specifiers[0].version)
        return any(
            specifier.operator in {">=", ">"} and Version(specifier.version) >= minimum
            for specifier in existing.specifier
        )

    @staticmethod
    def __merge_dependency_groups(existing: TOMLTable, generated: TOMLTable) -> None:
        """Append generated tools to existing groups without duplicate requirements.

        Args:
            existing: Dependency groups from the existing project file.
            generated: Dependency groups generated by Shiryu.

        Returns:
            None.
        """
        for group_name, generated_requirements in generated.items():
            if group_name not in existing:
                add_toml_entry(existing, group_name, deepcopy(generated_requirements))
                continue

            existing_requirements = [
                Requirement(str(requirement))
                for requirement in existing[group_name]
                if not isinstance(requirement, InlineTable)
            ]

            for requirement in generated_requirements:
                generated_requirement = Requirement(str(requirement))
                if not any(
                    PyProjectToml.__requirement_covers(
                        existing_requirement, generated_requirement
                    )
                    for existing_requirement in existing_requirements
                ):
                    existing[group_name].append(deepcopy(requirement))
                    existing_requirements.append(generated_requirement)

    @staticmethod
    def __merge_documents(existing: TOMLDocument, generated: TOMLDocument) -> None:
        """Keep existing project settings and add missing generated configuration.

        Args:
            existing: Existing `pyproject.toml` document to update.
            generated: Shiryu-generated `pyproject.toml` document.
        """
        for key, generated_value in generated.items():
            if key not in existing:
                existing.add(key, deepcopy(generated_value))
            elif isinstance(generated_value, (Table, InlineTable)):
                if not isinstance(existing[key], (Table, InlineTable)):
                    msg = f"Incompatible TOML table at {key}"
                    raise ValueError(msg)
                if key == "dependency-groups":
                    PyProjectToml.__merge_dependency_groups(
                        existing[key], generated_value
                    )
                    continue
                dynamic_fields = (
                    frozenset(str(field) for field in existing[key].get("dynamic", []))
                    if key == "project"
                    else frozenset()
                )
                merge_toml_table(
                    existing[key],
                    generated_value,
                    skip=dynamic_fields,
                    path=(key,),
                )

    def merge(self, generated: Self) -> None:
        """Add missing generated settings while preserving existing ones.

        Args:
            generated: Project document containing generated defaults.
        """
        self.__merge_documents(self._document, generated._document)

    @staticmethod
    def __project_metadata_from_document(
        toml_document: TOMLDocument, default_metadata: ProjectMetadata
    ) -> ProjectMetadata:
        """Read project name, version, and authors while retaining missing defaults.

        Args:
            toml_document: `pyproject.toml` document to read.
            default_metadata: Metadata values used when fields are absent.

        Returns:
            Project metadata read from TOML with defaults for missing fields.
        """
        parsed: dict[str, Any] = tomllib.loads(dumps(toml_document))
        project = parsed.get("project")
        if project is None:
            return default_metadata

        project_name = project.get("name", default_metadata.name)
        project_version = project.get("version", default_metadata.version)

        project_authors = project.get("authors")
        if project_authors is None:
            authors = default_metadata.authors
        else:
            default_author = next(iter(default_metadata.authors), ProjectAuthor())
            parsed_authors: set[ProjectAuthor] = set()
            for project_author in project_authors:
                author_name = project_author.get("name", default_author.name)
                author_email = project_author.get("email", default_author.email)
                parsed_authors.add(ProjectAuthor(name=author_name, email=author_email))
            authors = frozenset(parsed_authors)

        return ProjectMetadata(project_name, project_version, authors)

    def project_metadata(self, default_metadata: ProjectMetadata) -> ProjectMetadata:
        """Read project metadata, using defaults for absent fields.

        Args:
            default_metadata: Metadata values used when fields are absent.

        Returns:
            Project metadata read from this document.
        """
        return PyProjectToml.__project_metadata_from_document(
            self._document, default_metadata
        )

    def to_string(self) -> str:
        """Serialize the current project document.

        Returns:
            TOML contents including preserved comments and formatting.
        """
        return dumps(self._document)
