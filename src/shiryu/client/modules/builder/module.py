"""module module."""

import asyncio
from pathlib import PurePosixPath
from typing import Annotated, Final, final

import dagger
from dagger_clients.core import Changeset, Container, Directory, Secret
from packaging.version import Version

from ....base.module import (
    PLATFORM_DAGGER_DEFAULT,
    PlatformDaggerType,
    PlatformType,
    ProjectMetadata,
)
from ....base.utils.dagger.metadata import DaggerModuleMetadata
from ....base.utils.scm.github import (
    GitHubWorkflowId,
    build_github_action,
    build_github_workflow_checkout_job,
    build_github_workflow_job,
)
from ....base.utils.scm.gitlab import (
    GitLabStageId,
    build_gitlab_job,
    build_gitlab_stage_job,
)
from ...context import DistributionPackage, SDKClientModuleInitContextDirectory
from ...module import SDKClientModule, SDKClientModuleInitializer
from ...utils.dagger.client import container_uv
from ...utils.path import DISTRIBUTABLE_FOLDER, DISTRIBUTABLE_PATH

RepositoryUrlDaggerType = Annotated[str, dagger.Doc("Repository to push distributable")]
OptionalRepositoryUserType = Secret | None
OptionalRepositoryUserDaggerType = Annotated[
    OptionalRepositoryUserType, dagger.Doc("Repository user")
]
OPTIONAL_REPOSITORY_USER_DAGGER_DEFAULT: Final = None
RepositoryTokenDaggerType = Annotated[
    Secret, dagger.Doc("Repository token (used as password with a username)")
]


class BuilderInitializer(SDKClientModuleInitializer):
    """Builderinitializer class."""

    @classmethod
    def _init_context_directory(
        cls,
        init_context_directory: SDKClientModuleInitContextDirectory,
        sdk_dagger_module_metadata: DaggerModuleMetadata,
        project_metadata: ProjectMetadata,
    ) -> SDKClientModuleInitContextDirectory:
        """Initialize and return the SDK module directory context.

        Args:
            init_context_directory: SDK module initialization directory context.
            sdk_dagger_module_metadata: Dagger module metadata.
            project_metadata: Project metadata.

        Returns:
            The updated SDK module initialization directory context.
        """
        init_context_directory = super()._init_context_directory(
            init_context_directory, sdk_dagger_module_metadata, project_metadata
        )
        sdk_module_cls = Builder
        sdk_module_name = sdk_module_cls.name()
        sdk_module_function_publish = sdk_module_cls.publish
        sdk_module_function_test = sdk_module_cls.test
        # VCS
        # exclude files folders
        init_context_directory.vcs.exclude_files_folders.add(
            f"/{DISTRIBUTABLE_FOLDER}/"
        )
        # SCM
        sdk_dagger_module_metadata_git_ref_name = (
            sdk_dagger_module_metadata.git_ref_name
        )
        # GitHub
        github_action_builder_publish = build_github_action(
            sdk_module_name, sdk_module_function_publish, sdk_dagger_module_metadata
        )
        github_action_builder_test = build_github_action(
            sdk_module_name, sdk_module_function_test, sdk_dagger_module_metadata
        )
        init_context_directory.scm.github_actions_workflows.actions.update(
            {github_action_builder_publish, github_action_builder_test}
        )
        pre_steps = (build_github_workflow_checkout_job(),)
        init_context_directory.scm.github_actions_workflows.workflows[
            GitHubWorkflowId.PUBLISH
        ].add(
            build_github_workflow_job(
                github_action_builder_publish,
                sdk_dagger_module_metadata_git_ref_name,
                pre_steps,
            )
        )
        init_context_directory.scm.github_actions_workflows.workflows[
            GitHubWorkflowId.QUALITY
        ].add(
            build_github_workflow_job(
                github_action_builder_test,
                sdk_dagger_module_metadata_git_ref_name,
                pre_steps,
            )
        )
        # GitLab
        gitlab_job_builder_publish = build_gitlab_job(
            sdk_module_name,
            sdk_module_function_publish,
            sdk_dagger_module_metadata_git_ref_name,
        )
        gitlab_job_builder_test = build_gitlab_job(
            sdk_module_name,
            sdk_module_function_test,
            sdk_dagger_module_metadata_git_ref_name,
        )
        init_context_directory.scm.gitlab_jobs_stages.jobs.update(
            {gitlab_job_builder_publish, gitlab_job_builder_test}
        )
        gitlab_stage_id_quality = GitLabStageId.QUALITY
        init_context_directory.scm.gitlab_jobs_stages.stages[
            gitlab_stage_id_quality
        ].add(build_gitlab_stage_job(gitlab_stage_id_quality, gitlab_job_builder_test))
        gitlab_stage_id_publish = GitLabStageId.PUBLISH
        init_context_directory.scm.gitlab_jobs_stages.stages[
            gitlab_stage_id_publish
        ].add(
            build_gitlab_stage_job(gitlab_stage_id_publish, gitlab_job_builder_publish)
        )
        # dependency groups
        init_context_directory.dependency_groups.add(
            sdk_module_cls,
            {
                # https://github.com/astral-sh/uv/releases/tag/0.4.16
                # >= 0.4.16: Add uv publish (#7475)
                # https://github.com/astral-sh/uv/blob/0.4.16/pyproject.toml#L10
                DistributionPackage("uv", Version("0.4.16"), Version("3.8"))
            },
        )
        return init_context_directory


@dagger.object_type
class Builder(SDKClientModule):
    """Python SDK builder."""

    @staticmethod
    def _initializer_cls() -> type[BuilderInitializer]:
        """Initializer class.

        Returns:
            The initializer class.
        """
        return BuilderInitializer

    @final
    @classmethod
    def _distributable_output_path(cls, platform: PlatformType) -> PurePosixPath:
        """Returns the distributable output path.

        Args:
            platform: The target platform.

        Returns:
            The distributable output path.
        """
        return DISTRIBUTABLE_PATH / platform

    @final
    @classmethod
    def __build_container(
        cls, container: Container, platform: PlatformType, clean: bool
    ) -> Container:
        """Build wheel in the distributable directory container.

        Args:
            container: Project container.
            platform: The container platform.
            clean: Whether to clean project distributables before build or not.

        Returns:
            A container with the distributable directory.
        """
        output_path_str = str(cls._distributable_output_path(platform))
        build_command = cls._build_uv_run_command(
            ["uv", "build", f"--out-dir={output_path_str}"]
        )
        if clean:
            container.with_exec(["rm", "--recursive", "--force", output_path_str])
        return container.with_exec(build_command)

    @final
    @classmethod
    def __build(cls, container: Container, platform: PlatformType) -> Directory:
        """Build wheel in the distributable directory.

        Args:
            container: Project container.
            platform: The container platform.

        Returns:
            A directory with the distributable directory.
        """
        return (
            cls.__build_container(container, platform, False)
            .directory(".")
            .filter(include=[DISTRIBUTABLE_FOLDER])
        )

    @final
    @classmethod
    async def __publish(
        cls,
        container: Container,
        repository_url: RepositoryUrlDaggerType,
        repository_token: RepositoryTokenDaggerType,
        repository_user: OptionalRepositoryUserType,
        platform: PlatformType,
    ) -> None:
        """Publish distributable.

        Args:
            container: SDK container with project distributable.
            repository_url: Repository to push distributable.
            repository_token: Repository token (used as password with a username).
            repository_user: Repository user.
            platform: The container platform.
        """
        container = cls.__build_container(container, platform, True)
        deploy_command = cls._build_uv_run_command(
            [
                "uv",
                "publish",
                f"--publish-url={repository_url}",
                str(cls._distributable_output_path(platform) / "*"),
            ]
        )
        if repository_user:
            container = container.with_secret_variable(
                "UV_PUBLISH_USERNAME", repository_user
            ).with_secret_variable("UV_PUBLISH_PASSWORD", repository_token)
        else:
            container = container.with_secret_variable(
                "UV_PUBLISH_TOKEN", repository_token
            )
        await container.with_exec(deploy_command).sync()

    @final
    @dagger.function(doc="Build distributable for the project.")
    async def build(
        self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
    ) -> Changeset:
        """Build distributable for the project.

        Args:
            platform: The container platform.

        Returns:
            Changeset containing built distributables.
        """
        source = self.source
        exclude = []
        container = await self._exec_container(source, exclude, platform)
        return self.__build(container, platform).changes(source)

    @final
    @dagger.function(doc="Publish project distributable.")
    async def publish(
        self,
        repository_url: RepositoryUrlDaggerType,
        repository_token: RepositoryTokenDaggerType,
        *,
        repository_user: OptionalRepositoryUserDaggerType = (
            OPTIONAL_REPOSITORY_USER_DAGGER_DEFAULT
        ),
        platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT,
    ) -> None:
        """Publish project distributable.

        Args:
            repository_url: Repository to push distributable.
            repository_token: Repository token (used as password with a username).
            repository_user: Repository user.
            platform: The container platform.

        Returns:
            Status message indicating publishing result.
        """
        exclude = []
        container = await self._exec_container(self.source, exclude, platform)
        await self.__publish(
            container, repository_url, repository_token, repository_user, platform
        )

    @final
    @dagger.function(doc="Test installability and uninstallability for the project.")
    @dagger.check
    async def test(
        self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
    ) -> None:
        """Test installability and uninstallability for the project.

        Args:
            platform: The container platform.

        Raises:
            dagger.ExecError: If test execution fails.
        """
        initializer = self._initializer_cls()
        source = self.source
        (
            container_security_audit_file,
            dependencies_security_audit_file,
        ) = await asyncio.gather(
            self._container_security_audit_file(source),
            self._dependencies_security_audit_file(source),
        )
        exclude = []
        container = await self._exec_container(source, exclude, platform)
        project_metadata = await self._get_project_metadata(
            source, self.project_name, platform, container_security_audit_file
        )
        package_name = project_metadata.name
        package_name_version = f"{package_name}=={project_metadata.version}"
        directory = self.__build(container, platform)
        uv_cmd = initializer._uv_cmd()
        await (
            (
                await container_uv(
                    platform,
                    container_security_audit_file,
                    dependencies_security_audit_file,
                )
            )
            .with_directory(".", directory)
            .with_exec([*uv_cmd, "venv"])
            .with_exec(
                [
                    *uv_cmd,
                    "pip",
                    "install",
                    f"--find-links={self._distributable_output_path(platform)}",
                    package_name_version,
                ]
            )
            .with_exec([*uv_cmd, "pip", "uninstall", package_name])
            .sync()
        )


sdk_module: Final = Builder
