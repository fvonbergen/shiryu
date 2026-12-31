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
from .context import SDKModuleInitContextContainer, SDKModuleInitContextDirectory
from .templates import COMMON_TEMPLATES_PATH
from .utils.class_name import ClassName
from .utils.dagger.client import container_debian, container_git
from .utils.dagger.file import TargetFile
from .utils.dagger.function import DaggerBase, ProjectNameType, SourceType
from .utils.dagger.metadata import DaggerModuleMetadata, get_dagger_module_metadata
from .utils.scm.common import SCM
from .utils.scm.github import github_templates
from .utils.scm.gitlab import (
    GITLAB_FOLDER,
    GITLAB_JOBS_FOLDER,
    GitLabJob,
    gitlab_templates,
)
from .utils.scm.templates import SCM_TEMPLATES_PATH
from .utils.template.renderer import Template, TemplateFile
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
IsUpdateType = bool
IsUpdateDaggerType = Annotated[
    IsUpdateType, dagger.Doc("Whether to update project directory files or not")
]
IS_UPDATE_DAGGER_DEFAULT: Final = False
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
            SCM_TEMPLATES_PATH,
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
        directory: Directory,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> Directory:
        """Initialize the directory with the VCS folders and files.

        Args:
            project_authors: Project authors.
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
        return container.directory(".")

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
            COMMON_TEMPLATES_PATH,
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
            COMMON_TEMPLATES_PATH,
            cls._trivyignore_sdk_template_file(),
            _trivyignore_sdk_template_mapping,
        )

    @classmethod
    def _add_templates(
        cls,
        init_context_directory: SDKModuleInitContextDirectoryT,
        project_metadata: ProjectMetadata,
    ) -> None:
        """Add the files to generate to the initialization directory context.

        Called once every module has filled the context, so the templates can use the
        data of all of them.

        Args:
            init_context_directory: SDK module initialization directory context.
            project_metadata: Project metadata.
        """
        # README.md
        init_context_directory.templates.add(
            cls._readme_md_template(project_metadata.name)
        )
        # LICENSE
        license_template_mapping = {}
        license_template = Template(
            COMMON_TEMPLATES_PATH,
            cls._license_template_file(),
            license_template_mapping,
        )
        init_context_directory.templates.add(license_template)
        # CHANGELOG.md
        changelog_md_template_mapping = {}
        changelog_md_template = Template(
            COMMON_TEMPLATES_PATH,
            TemplateFile(Path("CHANGELOG.md")),
            changelog_md_template_mapping,
        )
        init_context_directory.templates.add(changelog_md_template)
        # .gitignore
        _gitignore_template_mapping = {
            "exclude": sorted(init_context_directory.vcs.exclude_files_folders)
        }
        _gitignore_template = Template(
            COMMON_TEMPLATES_PATH,
            TemplateFile(Path(".gitignore")),
            _gitignore_template_mapping,
        )
        init_context_directory.templates.add(_gitignore_template)

    @final
    @staticmethod
    def _add_scm_templates(
        init_context_directory: SDKModuleInitContextDirectoryT, scm: SCMType
    ) -> None:
        """Add the SCM's files to the initialization directory context.

        Args:
            init_context_directory: SDK module initialization directory context.
            scm: Project Source Code Management (SCM) list to be targeted or configured.
        """
        scm_context = init_context_directory.scm
        templates: list[Template] = []
        if SCM.GITHUB in scm:
            templates += github_templates(scm_context.github_actions_workflows)
        if SCM.GITLAB in scm:
            templates += gitlab_templates(scm_context.gitlab_jobs_stages)
        for template in templates:
            init_context_directory.templates.add(template)

    @classmethod
    async def _init_directory(
        cls,
        init_directory: Directory,
        init_context_directory: SDKModuleInitContextDirectoryT,
        project_metadata: ProjectMetadata,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> Directory:
        """Build the initialization directory.

        Args:
            init_directory: The dagger directory to initialize.
            init_context_directory: SDK module initialization directory context.
            project_metadata: Project metadata.
            platform: The container platform used for initialization.
            container_security_audit_file: Container security audit file.

        Returns:
            The initialization directory.
        """
        directory = await cls.__vcs_init(
            project_metadata.authors,
            init_directory,
            platform,
            container_security_audit_file,
        )
        for template in init_context_directory.templates.values():
            directory = directory.with_new_file(*template.render())
        for folder in init_context_directory.folders:
            directory = directory.with_directory(folder, core().directory())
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
    async def __build_init_directory(
        cls,
        sdk_dagger_module_metadata: DaggerModuleMetadata,
        project_metadata: ProjectMetadata,
        scm: SCMType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> Directory:
        """Returns a SDK module initialized directory.

        Args:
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
        # Add the files once the context is complete.
        initializer_cls._add_templates(init_context_directory, project_metadata)
        initializer_cls._add_scm_templates(init_context_directory, scm)
        # Build initialized directory.
        init_directory = core().directory()
        return await initializer_cls._init_directory(
            init_directory,
            init_context_directory,
            project_metadata,
            platform,
            container_security_audit_file,
        )

    @final
    @classmethod
    async def __build_output_directory(
        cls,
        init_directory: Directory,
        source: SourceType,
        is_update: IsUpdateType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> Changeset:
        """Return the differences between source and init directories.

        Args:
            init_directory: SDK module initialization directory.
            source: Project source directory.
            is_update: Whether to update project directory files or not.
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
        changeset = (
            source.with_directory(".", init_directory_filtered)
            if is_update
            else init_directory_filtered.with_directory(".", source)
        ).changes(source)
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
        _trivyignore_sdk_output_path_str = str(
            _trivyignore_sdk_template.template_file.output_path
        )
        return (
            TargetFile(
                source.file(_trivyignore_sdk_output_path_str),
                _trivyignore_sdk_output_path_str,
            )
            if await source.exists(
                _trivyignore_sdk_output_path_str, expected_type=ExistsType.REGULAR_TYPE
            )
            else TargetFile.from_template(_trivyignore_sdk_template)
        )

    async def _init(
        self,
        project_name: OptionalProjectNameType,
        is_update: IsUpdateType,
        scm: SCMType,
        platform: PlatformType,
    ) -> Changeset:
        """Returns a changeset to initialize a project with the SDK module directory.

        Args:
            project_name: Project name.
            is_update: Whether to update project directory files or not.
            scm: Project Source Code Management (SCM) list to be targeted or configured.
            platform: The container platform.

        Returns:
            A changeset to initialize a project with the SDK module directory.
        """
        source = self.source
        _project_name = self.project_name if project_name is None else project_name
        container_security_audit_file = await self._container_security_audit_file(
            source
        )
        # Gather metadata.
        sdk_dagger_module_metadata, project_metadata = await self._get_metadata(
            source, _project_name, platform, container_security_audit_file
        )
        # Build an initialized directory.
        init_directory = await self.__build_init_directory(
            sdk_dagger_module_metadata,
            project_metadata,
            scm,
            platform,
            container_security_audit_file,
        )
        # Merge the SDK module initialized directory with the project output directory.
        return await self.__build_output_directory(
            init_directory, source, is_update, platform, container_security_audit_file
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
