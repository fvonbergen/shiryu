"""context module."""

from dataclasses import dataclass, field
from typing import final

from packaging.version import Version

from ..base.context import SDKModuleInitContextDirectory
from ..base.utils.class_name import ClassName


@final
@dataclass(frozen=True, slots=True)
class DistributionPackage:
    """DistributionPackage class.

    Attributes:
        name: Distribution package name.
        lower_bound_version: Lower bound version for the distribution package.
        lower_bound_requires_python: Lower bound requires python for the distribution
            package.
    """

    name: str
    lower_bound_version: Version
    lower_bound_requires_python: Version


@final
@dataclass(frozen=True, slots=True)
class DependencyGroupSpecifiers:
    """DependencyGroupSpecifiers class.

    Attributes:
        name: Dependency group name.
        sprecifiers: The specifiers.
    """

    name: str
    specifiers: frozenset[str]


type DependencyGroupsKey = type[ClassName]
type DependencyGroupsValue = set[DistributionPackage]


@final
class DependencyGroups(dict[DependencyGroupsKey, DependencyGroupsValue]):
    """Dictionary of Python SDK dependency groups."""

    def __setitem__(
        self, key: DependencyGroupsKey, value: DependencyGroupsValue
    ) -> None:
        """Set a key without overwriting an existing entry.

        Args:
            key: Dependency group key.
            value: Dependency group value.

        Raises:
            AssertionError: If `key` already exists in the mapping.
        """
        if key in self:
            msg = f"Key already exists and cannot be overwritten: {key!r}"
            raise KeyError(msg)

        super().__setitem__(key, value)

    def add(self, key: DependencyGroupsKey, value: DependencyGroupsValue) -> None:
        """Add `key` with `value`, or merge into the existing set if present.

        Args:
            key: Dependency group key.
            value: Package set to store or merge.

        Returns:
            None.
        """
        if key in self:
            self[key].update(value)
        else:
            self[key] = set(value)

    @property
    def as_specifiers(self) -> frozenset[DependencyGroupSpecifiers]:
        """Dependency groups as specifiers.

        Returns:
            Dependency groups as specifiers.
        """
        return frozenset(
            DependencyGroupSpecifiers(
                dependency_group.name(),
                frozenset(
                    f"{distribution_package.name}>={distribution_package.lower_bound_version}"
                    for distribution_package in distribution_packages
                ),
            )
            for dependency_group, distribution_packages in self.items()
        )

    @property
    def lower_bound_requires_python(self) -> Version:
        """Lower bound requires python of the dependency groups.

        Returns:
            Lower bound requires python of the dependency groups.
        """
        return max(
            (
                distribution_package.lower_bound_requires_python
                for distribution_packages in self.values()
                for distribution_package in distribution_packages
            ),
            default=Version("0.0"),
        )


type SourceCodeFilesFolders = set[str]


@final
@dataclass(slots=True)
class SDKClientModuleInitContextDirectory(SDKModuleInitContextDirectory):
    """Python specific implementation of SDKModuleInitContextDirectory.

    Attributes:
        dependency_groups: Python package dependency groups.
        source_code_files_folders: Source code files and folders.
    """

    dependency_groups: DependencyGroups = field(default_factory=DependencyGroups)
    source_code_files_folders: SourceCodeFilesFolders = field(default_factory=set)
