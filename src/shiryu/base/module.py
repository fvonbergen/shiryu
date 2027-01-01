"""module package."""

import asyncio
import logging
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
from .templates import COMMON_JINJA_ENVIRONMENT
from .utils.class_name import ClassName
from .utils.dagger.client import container_debian, container_git
from .utils.dagger.directory import directory_with_new_file
from .utils.dagger.file import TargetFile
from .utils.dagger.function import DaggerBase, ProjectNameType, SourceType
from .utils.dagger.metadata import DaggerModuleMetadata, get_dagger_module_metadata
from .utils.scm.common import SCM
from .utils.scm.github import (
    GitHubWorkflowId,
    build_github_action,
    build_github_workflow_checkout_job,
    build_github_workflow_job,
    github_templates,
)
from .utils.scm.gitlab import (
    GITLAB_FOLDER,
    GITLAB_JOBS_FOLDER,
    GitLabJob,
    GitLabStageId,
    build_gitlab_job,
    build_gitlab_stage_job,
    gitlab_templates,
)
from .utils.scm.templates import SCM_JINJA_ENVIRONMENT
from .utils.sync import LOCK_FILE, dump_lock, is_valid, load_lock
from .utils.template import Template, TemplateFile
from .utils.vcs import VCS_PRIMARY_BRANCH, VCS_USER_EMAIL_DEFAULT, VCS_USER_NAME_DEFAULT

logger: Final = logging.getLogger(__name__)

# PINNED: gitlab docker version (2026/11/22)
GITLAB_DOCKER_VERSION: Final = Version("29.10.0")
PROJECT_VERSION_DEFAULT: Final = "0.0.0"
# Optional file of the project with the vulnerabilities to ignore.
TRIVYIGNORE_FILE_NAME: Final = f"trivyignore.{SDK_PACKAGE_NAME}"
# Files are numbered so that their paths never reach the shell. The first merge finds
# the conflicts and the second one keeps the project's lines in them.
MERGE_SCRIPT: Final = (
    "mkdir out && touch out/conflicts && for file in ours/*; do name=${file#ours/}; "
    "git merge-file -p ours/$name base/$name theirs/$name > /dev/null "
    "|| echo $name >> out/conflicts; "
    "git merge-file -p --ours ours/$name base/$name theirs/$name > out/$name; done"
)
# Does nothing if there are commits. The unused index keeps the staged files out of the
# commit, and the project's hooks are skipped.
ROOT_COMMIT_SCRIPT: Final = (
    "git rev-parse --verify --quiet HEAD || GIT_INDEX_FILE=/tmp/root-commit-index "
    'git -c user.name="$1" -c user.email="$2" commit --allow-empty --no-verify '
    '--message="chore: initialize empty root commit" --message="$3"'
)
ROOT_COMMIT_BODY: Final = (
    "Create an empty root commit with zero parents and no file changes to\n"
    "serve as a stable rebase and history anchor for subsequent commits."
)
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
OverwriteType = bool
OverwriteDaggerType = Annotated[
    OverwriteType,
    dagger.Doc("Whether to replace the existing files with the generated ones"),
]
OVERWRITE_DAGGER_DEFAULT: Final = False
SCMType = list[SCM]
SCMDaggerType = Annotated[
    SCMType,
    dagger.Doc(
        "Project Source Code Management (SCM) list to be targeted or configured"
    ),
]
SCM_DAGGER_DEFAULT: Final = [SCM.GITHUB]


def stale() -> None:
    """Names the CI call `generate stale`, which Dagger provides for generators."""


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


def _root_commit_command(project_authors: ProjectAuthors) -> list[str]:
    """Build the command that writes the root commit if the repository has none.

    Args:
        project_authors: Project authors.

    Returns:
        The command.
    """
    # Git needs both values.
    author = min(
        (author for author in project_authors if author.name and author.email),
        key=lambda author: author.name,
        default=ProjectAuthor(),
    )
    args = [author.name, author.email, ROOT_COMMIT_BODY]
    return ["sh", "-ec", ROOT_COMMIT_SCRIPT, "sh", *args]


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
        # SCM
        # GitHub
        github_action = build_github_action(
            "generate", stale, sdk_dagger_module_metadata.target_version
        )
        init_context_directory.scm.github_actions_workflows.actions.add(github_action)
        init_context_directory.scm.github_actions_workflows.workflows[
            GitHubWorkflowId.QUALITY
        ].add(
            build_github_workflow_job(
                github_action, (build_github_workflow_checkout_job(),)
            )
        )
        # GitLab
        gitlab_job = build_gitlab_job("generate", stale)
        init_context_directory.scm.gitlab_jobs_stages.jobs.add(gitlab_job)
        gitlab_stage_id_quality = GitLabStageId.QUALITY
        init_context_directory.scm.gitlab_jobs_stages.stages[
            gitlab_stage_id_quality
        ].add(build_gitlab_stage_job(gitlab_stage_id_quality, gitlab_job))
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
        container = (
            (await container_git(platform, container_security_audit_file))
            .with_directory(".", directory)
            .with_exec(["git", "init", "--initial-branch", VCS_PRIMARY_BRANCH])
        )
        return container.with_exec(_root_commit_command(project_authors)).directory(".")

    @final
    @staticmethod
    def _readme_md_template_file() -> TemplateFile:
        """README.md template file.

        Returns:
            The README.md template file.
        """
        return TemplateFile(Path("README.md"))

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
        readme_md_template_mapping = {
            "project_name": project_metadata.name.capitalize()
        }
        readme_md_template = Template(
            COMMON_JINJA_ENVIRONMENT,
            cls._readme_md_template_file(),
            readme_md_template_mapping,
        )
        init_context_directory.templates.add(readme_md_template)
        # LICENSE
        license_template_mapping = {}
        license_template = Template(
            COMMON_JINJA_ENVIRONMENT,
            cls._license_template_file(),
            license_template_mapping,
        )
        init_context_directory.templates.add(license_template)
        # CHANGELOG.md
        changelog_md_template_mapping = {}
        changelog_md_template = Template(
            COMMON_JINJA_ENVIRONMENT,
            TemplateFile(Path("CHANGELOG.md")),
            changelog_md_template_mapping,
        )
        init_context_directory.templates.add(changelog_md_template)
        # .gitignore
        _gitignore_template_mapping = {
            "exclude": sorted(init_context_directory.vcs.exclude_files_folders)
        }
        _gitignore_template = Template(
            COMMON_JINJA_ENVIRONMENT,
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
    async def _lock_dependencies(
        cls,
        directory: Directory,
        platform: PlatformType,  # noqa: ARG003
        container_security_audit_file: TargetFile,  # noqa: ARG003
    ) -> Directory:
        """Lock the project dependencies.

        Args:
            directory: The project directory, with its final files.
            platform: The container platform.
            container_security_audit_file: Container security audit file.

        Returns:
            The directory with the dependencies locked.
        """
        return directory

    @final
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
            directory = directory_with_new_file(directory, template)
        for folder in init_context_directory.folders:
            directory = directory.with_directory(folder, core().directory())
        directory = directory.with_new_file(
            LOCK_FILE,
            dump_lock(
                {
                    path: template.contents
                    for path, template in init_context_directory.templates.items()
                }
            ),
        )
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
    async def __update_files(
        cls,
        init_directory: Directory,
        source: SourceType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> dict[str, str]:
        """Bring SDK changes into the project's files.

        Each file is merged using what the SDK generated last time, stored in the lock
        file, as the common base.

        Args:
            init_directory: SDK module initialization directory.
            source: Project source directory.
            platform: The container platform.
            container_security_audit_file: Container security audit file.

        Returns:
            New contents, keyed by path, of the lock file and of the changed files.
        """
        # generated: what the SDK renders now.
        generated = load_lock(await init_directory.file(LOCK_FILE).contents())
        # previous: what the project's lock file recorded.
        previous = (
            load_lock(await source.file(LOCK_FILE).contents())
            if await source.exists(LOCK_FILE)
            else {}
        )
        # Missing files are not merged: they are created from `init_directory`.
        current = {
            path: await source.file(path).contents()
            for path in generated
            if await source.exists(path)
        }
        # Without a previous version, the merge results in SDK's version.
        base = {path: previous.get(path, current[path]) for path in current}
        updated: dict[str, str] = {}
        # Keep the entries of the files not generated this time, e.g. another SCM's.
        lock = previous | generated
        if current:
            # Three-way merge: ours is the project, theirs is the SDK.
            merge_directory = core().directory()
            for index, path in enumerate(current):
                merge_directory = (
                    merge_directory.with_new_file(f"ours/{index}", current[path])
                    .with_new_file(f"base/{index}", base[path])
                    .with_new_file(f"theirs/{index}", generated[path])
                )
            merged_directory = (
                (await container_git(platform, container_security_audit_file))
                .with_directory("/merge", merge_directory)
                .with_workdir("/merge")
                .with_exec(["sh", "-ec", MERGE_SCRIPT])
                .directory("out")
            )
            conflicts = (await merged_directory.file("conflicts").contents()).split()
            for index, path in enumerate(current):
                # The merge changes the file: record the new version in the lock.
                merged = await merged_directory.file(str(index)).contents()
                if not is_valid(path, merged):
                    # Leave the file alone and try again on the next run.
                    logger.warning(
                        "%s was not updated: the merge result is not valid.", path
                    )
                    lock[path] = base[path]
                    continue
                if str(index) in conflicts:
                    logger.warning(
                        "%s: your lines were kept where Shiryu changed them too.", path
                    )
                # The merge changes the file: record the new version in the lock.
                if merged != current[path]:
                    updated[path] = merged
                elif path in previous:
                    # Nothing to apply, so the lock stays, e.g. after a release.
                    lock[path] = previous[path]
        updated[LOCK_FILE] = dump_lock(lock)
        return updated

    @final
    @classmethod
    async def __build_output_directory(  # noqa: PLR0913, PLR0917
        cls,
        init_directory: Directory,
        source: SourceType,
        overwrite: OverwriteType,
        project_authors: ProjectAuthors,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> Changeset:
        """Return the differences between source and init directories.

        Args:
            init_directory: SDK module initialization directory.
            source: Project source directory.
            overwrite: Whether to replace the existing files with the generated ones.
            project_authors: Project authors.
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
        if overwrite:
            output_directory = source.with_directory(".", init_directory_filtered)
        else:
            # The project's files win and the missing ones are created.
            output_directory = init_directory_filtered.with_directory(".", source)
            updated_files = await cls.__update_files(
                init_directory, source, platform, container_security_audit_file
            )
            for path, contents in updated_files.items():
                output_directory = output_directory.with_new_file(path, contents)
        # An initialized project may still lack the root commit.
        if is_vcs_init:
            git_directory = (
                (await container_git(platform, container_security_audit_file))
                .with_directory(".", source)
                .with_exec(_root_commit_command(project_authors))
                .directory(".git")
            )
            output_directory = output_directory.with_directory(".git", git_directory)
        # Lock after merging, so the lock matches the project's final dependencies.
        output_directory = await cls._initializer_cls()._lock_dependencies(
            output_directory, platform, container_security_audit_file
        )
        return output_directory.changes(source)

    @final
    @classmethod
    async def _container_security_audit_file(cls, source: SourceType) -> TargetFile:
        """Get the container security audit file.

        Args:
            source: Project source directory.

        Returns:
            The container security audit file.
        """
        output_path = PurePosixPath(TRIVYIGNORE_FILE_NAME)
        if await source.exists(
            TRIVYIGNORE_FILE_NAME, expected_type=ExistsType.REGULAR_TYPE
        ):
            return TargetFile(source.file(TRIVYIGNORE_FILE_NAME), output_path)
        return TargetFile(core().file(TRIVYIGNORE_FILE_NAME, ""), output_path)

    async def _init(
        self,
        project_name: OptionalProjectNameType,
        overwrite: OverwriteType,
        scm: SCMType,
        platform: PlatformType,
    ) -> Changeset:
        """Returns a changeset to initialize a project with the SDK module directory.

        Args:
            project_name: Project name.
            overwrite: Whether to replace the existing files with the generated ones.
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
            init_directory,
            source,
            overwrite,
            project_metadata.authors,
            platform,
            container_security_audit_file,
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
