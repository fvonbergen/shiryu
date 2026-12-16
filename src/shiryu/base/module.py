"""module package."""

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath
from typing import Annotated, Final, final

import dagger
from dagger_clients.core import (
    Changeset,
    Container,
    Directory,
    ExistsType,
    Platform,
    core,
)
from packaging.version import Version

from .._package import SDK_PACKAGE_NAME
from .context import (
    SDKModuleInitContextContainer,
    SDKModuleInitContextDirectory,
    SDKModuleInitContextDirectoryScm,
    SDKModuleInitContextDirectoryVcs,
)
from .templates import COMMON_JINJA_ENVIRONMENT
from .utils.class_name import ClassName
from .utils.dagger.client import container_debian, container_git
from .utils.dagger.directory import directory_with_new_file
from .utils.dagger.file import TargetFile
from .utils.dagger.function import DaggerBase, ProjectNameType, SourceType
from .utils.dagger.metadata import DaggerModuleMetadata, get_dagger_module_metadata
from .utils.scm.common import SCM
from .utils.scm.github import github_init
from .utils.scm.gitlab import GITLAB_FOLDER, GITLAB_JOBS_FOLDER, GitLabJob, gitlab_init
from .utils.scm.templates import SCM_JINJA_ENVIRONMENT
from .utils.template import Template, TemplateFile
from .utils.vcs import VCS_PRIMARY_BRANCH, VCS_USER_EMAIL_DEFAULT, VCS_USER_NAME_DEFAULT

# PINNED: gitlab docker version (2026/11/22)
GITLAB_DOCKER_VERSION: Final = Version("29.10.0")
PROJECT_VERSION_DEFAULT: Final = "0.0.0"
OptionalProjectNameType = ProjectNameType | None
OptionalProjectNameDaggerType = Annotated[
    OptionalProjectNameType, dagger.Doc("Project name")
]
OPTIONAL_PROJECT_NAME_DAGGER_DEFAULT: Final = None
# dagger_clients.core.Platform is built with: <os>/<platform_variant>
# opencontainers image spec documentation: https://github.com/opencontainers/image-spec/blob/main/image-index.md#image-index-property-descriptions
# Go Language documentation:
# - GOOS/GOARCH: https://go.dev/doc/install/source#environment
PlatformType = Platform
PlatformDaggerType = Annotated[
    PlatformType, dagger.Doc("Platform config OS and architecture in a Container")
]
PLATFORM_DAGGER_DEFAULT: Final = Platform("linux/amd64")
OverrideType = bool
OverrideDaggerType = Annotated[
    OverrideType, dagger.Doc("Whether to override project directory files or not")
]
OVERRIDE_DAGGER_DEFAULT: Final = False
SCMType = list[SCM]
SCMDaggerType = Annotated[
    SCMType,
    dagger.Doc(
        "Project Source Code Management (SCM) list to be targeted or configured"
    ),
]
SCM_DAGGER_DEFAULT: Final = [SCM.GITLAB]


@final
@dataclass(frozen=True, slots=True)
class ProjectAuthor:
    """ProjectAuthor."""

    name: str = field(default=VCS_USER_NAME_DEFAULT, kw_only=True)
    email: str = field(default=VCS_USER_EMAIL_DEFAULT, kw_only=True)


type ProjectAuthors = frozenset[ProjectAuthor]


@final
@dataclass(frozen=True, slots=True)
class ProjectMetadata:
    """ProjectMetadata class."""

    name: str
    version: str
    authors: frozenset[ProjectAuthor]


class SDKModuleInitializer[
    SDKModuleInitContextDirectoryT: SDKModuleInitContextDirectory
](ABC):
    """SDKModuleInitializer class."""

    @staticmethod
    @abstractmethod
    def _create_init_context_directory() -> SDKModuleInitContextDirectoryT:
        """Create an initialization context.

        Returns:
            An initialization context.
        """
        ...

    @classmethod
    def _init_context_directory(
        cls,
        init_context_directory: SDKModuleInitContextDirectoryT,
        sdk_dagger_module_metadata: DaggerModuleMetadata,
        project_metadata: ProjectMetadata,  # noqa: ARG003
    ) -> SDKModuleInitContextDirectoryT:
        """Initialize and return the SDK module directory context.

        Args:
            init_context_directory: SDK module initialization directory context.
            sdk_dagger_module_metadata: Dagger module metadata.
            project_metadata: Project metadata.

        Returns:
            The updated SDK module initialization directory context.
        """
        # gitlab/jobs/.dagger.yml
        dagger_name = "dagger"
        job_name = f".{dagger_name}"
        dagger_yml_template_mapping = {
            "docker_version": str(GITLAB_DOCKER_VERSION),
            "dagger_version": sdk_dagger_module_metadata.target_version,
        }
        dagger_yml_template = Template(
            SCM_JINJA_ENVIRONMENT,
            TemplateFile(
                Path(f"gitlab/{job_name}.yml"),
                output_directory=PurePosixPath(GITLAB_FOLDER) / GITLAB_JOBS_FOLDER,
            ),
            dagger_yml_template_mapping,
        )
        dagger_job = GitLabJob(dagger_name, job_name, dagger_yml_template, ())
        init_context_directory.scm.gitlab_jobs_stages.jobs.add(dagger_job)
        return init_context_directory

    @final
    @staticmethod
    async def __vcs_init(
        project_authors: ProjectAuthors,
        init_context_vcs: SDKModuleInitContextDirectoryVcs,
        directory: Directory,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> Directory:
        """Initialize the directory with the VCS folders and files.

        Args:
            project_authors: Project authors.
            init_context_vcs: SDK module initialization directory VCS context.
            directory: A directory to VCS initialize.
            platform: The container platform used for initialization.
            container_security_audit_file: Container security audit file.

        Returns:
            Returns a directory with the VCS folders and files.
        """
        # Set the initial branch.
        _project_authors = sorted(project_authors, key=lambda author: author.name)
        project_author = (
            _project_authors[0] if len(_project_authors) else ProjectAuthor()
        )
        container = (
            (await container_git(platform, container_security_audit_file))
            .with_directory(".", directory)
            .with_exec(["git", "init", "--initial-branch", VCS_PRIMARY_BRANCH])
            .with_exec(["git", "config", "user.name", project_author.name])
            .with_exec(["git", "config", "user.email", project_author.email])
        )
        # Write the root commit if necessary.
        empty_root_subject = "chore: initialize empty root commit"
        empty_root_body = (
            "Create an empty root commit with zero parents and no file changes to\n"
            "serve as a stable rebase and history anchor for subsequent commits."
        )
        try:
            # Check that repository has HEAD
            await container.with_exec(["git", "rev-parse", "--verify", "HEAD"]).sync()
        except dagger.ExecError:
            # Repository hasn't HEAD
            container = container.with_exec(
                [
                    "git",
                    "commit",
                    "--allow-empty",
                    "--message",
                    empty_root_subject,
                    "--message",
                    empty_root_body,
                ]
            )

        # .gitignore
        _gitignore_template_mapping = {
            "exclude": sorted(init_context_vcs.exclude_files_folders)
        }
        _gitignore_template = Template(
            COMMON_JINJA_ENVIRONMENT,
            TemplateFile(Path(".gitignore")),
            _gitignore_template_mapping,
        )
        _directory = container.directory(".")
        return directory_with_new_file(_directory, _gitignore_template)

    @final
    @staticmethod
    def __scm_init(
        directory: Directory,
        init_context_directory_scm: SDKModuleInitContextDirectoryScm,
        scm: SCMType,
    ) -> Directory:
        """Initialize the directory with the SCM's files and folders.

        Args:
            directory: A directory to SCM initialize.
            init_context_directory_scm: SDK module initialization SCM directory context.
            scm: Project Source Code Management (SCM) list to be targeted or configured.

        Returns:
            Returns a directory with the SCM's initialized.
        """
        if len(scm):
            if SCM.GITHUB in scm:
                directory = github_init(
                    directory, init_context_directory_scm.github_actions_workflows
                )
            if SCM.GITLAB in scm:
                directory = gitlab_init(
                    directory, init_context_directory_scm.gitlab_jobs_stages
                )
        return directory

    @final
    @staticmethod
    def _readme_md_template_file() -> TemplateFile:
        """README.md template file.

        Returns:
            The README.md template file.
        """
        return TemplateFile(Path("README.md"))

    @final
    @classmethod
    def _readme_md_template(cls, project_name: ProjectNameType) -> Template:
        """README.md template.

        Args:
            project_name: Project name.

        Returns:
            The README.md template.
        """
        readme_md_template_mapping = {"project_name": project_name.capitalize()}
        return Template(
            COMMON_JINJA_ENVIRONMENT,
            cls._readme_md_template_file(),
            readme_md_template_mapping,
        )

    @final
    @staticmethod
    def _license_template_file() -> TemplateFile:
        """LICENSE template file.

        Returns:
            The LICENSE template file.
        """
        # License file names must be SPDX compliant.
        # https://spdx.dev/learn/handling-license-info/
        return TemplateFile(
            Path("Apache-2.0"), output_file_name=PurePosixPath("LICENSE")
        )

    @final
    @staticmethod
    def _trivyignore_sdk_template_file() -> TemplateFile:
        """.trivyignore.<sdk> template file.

        Returns:
            The .trivyignore.<sdk> template file.
        """
        return TemplateFile(
            Path(".trivyignore.sdk"),
            output_file_name=PurePosixPath(f"trivyignore.{SDK_PACKAGE_NAME}"),
        )

    @final
    @classmethod
    def _trivyignore_sdk_template(cls) -> Template:
        """.trivyignore.<sdk> template.

        Returns:
            The .trivyignore.<sdk> template.
        """
        _trivyignore_sdk_template_mapping = {}
        return Template(
            COMMON_JINJA_ENVIRONMENT,
            cls._trivyignore_sdk_template_file(),
            _trivyignore_sdk_template_mapping,
        )

    @classmethod
    async def _init_directory(  # noqa: PLR0913, PLR0917
        cls,
        init_directory: Directory,
        init_context_directory: SDKModuleInitContextDirectoryT,
        project_metadata: ProjectMetadata,
        scm: SCMType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
        source: SourceType,  # noqa: ARG003
    ) -> Directory:
        """Build the initialization directory.

        Args:
            init_directory: The dagger directory to initialize.
            init_context_directory: SDK module initialization directory context.
            project_metadata: Project metadata.
            scm: Project Source Code Management (SCM) list to be targeted or configured.
            platform: The container platform used for initialization.
            container_security_audit_file: Container security audit file.
            source: The input project directory.

        Returns:
            The initialization directory.
        """
        directory = init_directory
        directory = await cls.__vcs_init(
            project_metadata.authors,
            init_context_directory.vcs,
            directory,
            platform,
            container_security_audit_file,
        )
        # README.md
        readme_md_template = cls._readme_md_template(project_metadata.name)
        directory = directory_with_new_file(directory, readme_md_template)
        # LICENSE
        license_template_mapping = {}
        license_template = Template(
            COMMON_JINJA_ENVIRONMENT,
            cls._license_template_file(),
            license_template_mapping,
        )
        directory = directory_with_new_file(directory, license_template)
        # CHANGELOG.md
        changelog_md_template_mapping = {}
        changelog_md_template = Template(
            COMMON_JINJA_ENVIRONMENT,
            TemplateFile(Path("CHANGELOG.md")),
            changelog_md_template_mapping,
        )
        directory = directory_with_new_file(directory, changelog_md_template)
        directory = cls.__scm_init(directory, init_context_directory.scm, scm)
        return directory


type SDKModuleInitializerType = type[SDKModuleInitializer]


class SDKModule[
    SDKModuleInitializerT: SDKModuleInitializerType,
    SDKModuleInitContextContainerT: SDKModuleInitContextContainer,
](DaggerBase, ClassName, ABC):
    """SDKModule class."""

    @staticmethod
    @abstractmethod
    def _initializer_cls() -> SDKModuleInitializerType:
        """Initializer class.

        Returns:
            The initializer class.
        """
        ...

    @classmethod
    def _generated_files_merged_on_init(cls) -> frozenset[PurePosixPath]:
        """Return generated files that should be merged even without update mode."""
        return frozenset()

    @classmethod
    async def _merge_generated_files(
        cls,
        init_directory: Directory,
        source: SourceType,  # noqa: ARG003
    ) -> Directory:
        """Return the generated directory after any module-specific file merges.

        Args:
            init_directory: Generated project directory.
            source: Existing project directory.

        Returns:
            The generated directory.
        """
        return init_directory

    @classmethod
    async def _get_project_metadata(
        cls,
        source: SourceType,
        project_name: ProjectNameType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> ProjectMetadata:
        """Get project metadata.

        Warning: It depends on the generated project files.

        Args:
            source: Project source directory.
            project_name: Project name.
            platform: The container platform.
            container_security_audit_file: Container security audit file.

        Returns:
            The project metadata.
        """
        project_author = ProjectAuthor()
        project_container = (
            await container_git(platform, container_security_audit_file)
        ).with_directory(".", source)
        try:
            project_author_name = (
                await project_container.with_exec(
                    ["git", "config", "user.name"]
                ).stdout()
            ).strip()
            project_author = replace(project_author, name=project_author_name)
        except dagger.QueryError:
            ...
        try:
            project_author_email = (
                await project_container.with_exec(
                    ["git", "config", "user.email"]
                ).stdout()
            ).strip()
            project_author = replace(project_author, email=project_author_email)
        except dagger.QueryError:
            ...
        return ProjectMetadata(
            project_name, PROJECT_VERSION_DEFAULT, frozenset({project_author})
        )

    @final
    @classmethod
    async def _get_metadata(
        cls,
        source: SourceType,
        project_name: ProjectNameType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> tuple[DaggerModuleMetadata, ProjectMetadata]:
        """Helper function to return metadata for the SDK Dagger module and project.

        Args:
            source: Project source directory.
            project_name: Project name.
            platform: The container platform.
            container_security_audit_file: Container security audit file.

        Returns:
            The SDK Dagger module and project metadata.
        """
        sdk_dagger_module_metadata, project_metadata = await asyncio.gather(
            get_dagger_module_metadata(),
            cls._get_project_metadata(
                source, project_name, platform, container_security_audit_file
            ),
        )
        return (sdk_dagger_module_metadata, project_metadata)

    @final
    @staticmethod
    async def __is_vcs_init(
        source: SourceType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> bool:
        """Whether the dagger directory is initialized or not.

        Args:
            source: The project source directory.
            platform: The container platform used for initialization.
            container_security_audit_file: Container security audit file.

        Returns:
            `True` if directory is git initialized, `False` otherwise.
        """
        is_vcs_init: bool
        try:
            await (
                (await container_git(platform, container_security_audit_file))
                .with_directory(".", source)
                .with_exec(["git", "rev-parse", "--is-inside-work-tree"])
                .sync()
            )
            is_vcs_init = True
        except dagger.QueryError:
            is_vcs_init = False
        return is_vcs_init

    @final
    @classmethod
    async def __build_init_directory(  # noqa: PLR0913, PLR0917
        cls,
        source: SourceType,
        sdk_dagger_module_metadata: DaggerModuleMetadata,
        project_metadata: ProjectMetadata,
        scm: SCMType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> Directory:
        """Returns a SDK module initialized directory.

        Args:
            source: Project source directory.
            sdk_dagger_module_metadata: SDK dagger module metadata.
            project_metadata: Project metadata.
            scm: Project Source Code Management (SCM) list to be targeted or configured.
            platform: The container platform.
            container_security_audit_file: Container security audit file.

        Returns:
            A SDK module initialized directory.
        """
        # Build the initialization context directory.
        initializer_cls = cls._initializer_cls()
        init_context_directory = initializer_cls._create_init_context_directory()
        init_context_directory = initializer_cls._init_context_directory(
            init_context_directory, sdk_dagger_module_metadata, project_metadata
        )
        # Build initialized directory.
        init_directory = core().directory()
        return await initializer_cls._init_directory(
            init_directory,
            init_context_directory,
            project_metadata,
            scm,
            platform,
            container_security_audit_file,
            source,
        )

    @final
    @classmethod
    async def __build_output_directory(
        cls,
        init_directory: Directory,
        source: SourceType,
        override: OverrideType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> Changeset:
        """Return the differences between source and init directories.

        Args:
            init_directory: SDK module initialization directory.
            source: Project source directory.
            override: Whether to override project directory files or not.
            platform: The container platform.
            container_security_audit_file: Container security audit file.

        Returns:
            Differences between `source` and `init_directory`.
        """
        # Check if project is git initialized.
        is_vcs_init = await cls.__is_vcs_init(
            source, platform, container_security_audit_file
        )
        # Merge directories.
        vcs_excludes = [".git/"] if is_vcs_init else []
        init_directory_filtered = init_directory.filter(exclude=vcs_excludes)
        if override:
            output_directory = source.with_directory(".", init_directory_filtered)
        else:
            output_directory = init_directory_filtered.with_directory(".", source)
            for path in cls._generated_files_merged_on_init():
                path_str = str(path)
                if await source.exists(path_str) and await init_directory.exists(
                    path_str
                ):
                    output_directory = output_directory.with_new_file(
                        path_str, await init_directory.file(path_str).contents()
                    )
        changeset = output_directory.changes(source)
        return changeset

    @final
    @classmethod
    async def _container_security_audit_file(cls, source: SourceType) -> TargetFile:
        """Get the container security audit file.

        Args:
            source: Project source directory.

        Returns:
            The container security audit file.
        """
        initializer_cls = cls._initializer_cls()
        _trivyignore_sdk_template = initializer_cls._trivyignore_sdk_template()
        _trivyignore_sdk_output_path = (
            _trivyignore_sdk_template.template_file.output_path
        )
        _trivyignore_sdk_output_path_str = str(_trivyignore_sdk_output_path)
        return (
            TargetFile(
                source.file(_trivyignore_sdk_output_path_str),
                _trivyignore_sdk_output_path,
            )
            if await source.exists(
                _trivyignore_sdk_output_path_str, expected_type=ExistsType.REGULAR_TYPE
            )
            else TargetFile.from_template(_trivyignore_sdk_template)
        )

    async def _init(
        self,
        project_name: OptionalProjectNameType,
        override: OverrideType,
        scm: SCMType,
        platform: PlatformType,
    ) -> Changeset:
        """Returns a changeset to initialize a project with the SDK module directory.

        Args:
            project_name: Project name.
            override: Whether to override project directory files or not.
            scm: Project Source Code Management (SCM) list to be targeted or configured.
            platform: The container platform.

        Returns:
            A changeset to initialize a project with the SDK module directory.
        """
        source = self.source
        generation_source = core().directory() if override else source
        _project_name = self.project_name if project_name is None else project_name
        container_security_audit_file = await self._container_security_audit_file(
            generation_source
        )
        # Gather metadata.
        sdk_dagger_module_metadata, project_metadata = await self._get_metadata(
            generation_source, _project_name, platform, container_security_audit_file
        )
        # Build an initialized directory.
        init_directory = await self.__build_init_directory(
            generation_source,
            sdk_dagger_module_metadata,
            project_metadata,
            scm,
            platform,
            container_security_audit_file,
        )
        if not override:
            init_directory = await self._merge_generated_files(init_directory, source)
        # Merge the SDK module initialized directory with the project output directory.
        return await self.__build_output_directory(
            init_directory, source, override, platform, container_security_audit_file
        )

    @staticmethod
    @abstractmethod
    def _create_init_context_container() -> SDKModuleInitContextContainerT:
        """Create an initialization context container.

        Returns:
            An initialization context container.
        """
        ...

    @classmethod
    def _init_context_container(
        cls, init_context_container: SDKModuleInitContextContainerT
    ) -> SDKModuleInitContextContainerT:
        """Initialize and return the SDK module container context.

        Args:
            init_context_container: SDK module initialization container context.

        Returns:
            The updated SDK module initialization container context.
        """
        init_context_container.container_packages.add("git")
        return init_context_container

    @classmethod
    async def _dependencies_security_audit_file(
        cls,
        source: SourceType,  # noqa: ARG003
    ) -> TargetFile | None:
        """Get the project dependencies security audit file.

        Args:
            source: Project source directory.

        Returns:
            The project dependencies security audit file.
        """
        return None

    @staticmethod
    async def _base_container(
        init_context_container: SDKModuleInitContextContainerT,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
        dependencies_security_audit_file: TargetFile | None,  # noqa: ARG004
    ) -> Container:
        """Base container.

        Args:
            init_context_container: SDK module initialization container context.
            platform: The container platform.
            container_security_audit_file: Container security audit file.
            dependencies_security_audit_file: Project dependencies security audit file.

        Returns:
            A base container.
        """
        return await container_debian(
            platform,
            container_security_audit_file,
            apt_packages=frozenset(init_context_container.container_packages),
        )

    @final
    @classmethod
    async def _init_container(
        cls,
        init_context_container: SDKModuleInitContextContainerT,
        source: SourceType,
        exclude: list[str],
        platform: PlatformType,
    ) -> Container:
        """Helper function to return an initialized container for the SDK module.

        Args:
            init_context_container: SDK module initialization container context.
            source: Project source directory.
            exclude: Exclude source files and folders.
            platform: The container platform.

        Returns:
            An initialized container for the SDK module.
        """
        (
            container_security_audit_file,
            dependencies_security_audit_file,
        ) = await asyncio.gather(
            cls._container_security_audit_file(source),
            cls._dependencies_security_audit_file(source),
        )
        return (
            await cls._base_container(
                init_context_container,
                platform,
                container_security_audit_file,
                dependencies_security_audit_file,
            )
        ).with_directory(".", source, exclude=exclude)

    @final
    async def _exec_container(
        self, source: SourceType, exclude: list[str], platform: PlatformType
    ) -> Container:
        """Helper function to return an initialized container for the SDK module.

        Args:
            source: Project source directory.
            exclude: Exclude source files and folders.
            platform: The container platform.

        Returns:
            An initialized container for the SDK module.
        """
        init_context_container = self._create_init_context_container()
        init_context_container = self._init_context_container(init_context_container)
        return await self._init_container(
            init_context_container, source, exclude, platform
        )
