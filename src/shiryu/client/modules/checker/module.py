"""module module."""

from pathlib import Path
from typing import Final, final

import dagger
from dagger_clients.core import Container, Directory
from packaging.version import Version

from ....base.module import (
    PLATFORM_DAGGER_DEFAULT,
    PlatformDaggerType,
    PlatformType,
    ProjectMetadata,
    SCMType,
)
from ....base.utils.dagger.directory import directory_with_new_file
from ....base.utils.dagger.file import TargetFile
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
from ....base.utils.template import Template, TemplateFile
from ...context import DistributionPackage, SDKClientModuleInitContextDirectory
from ...module import SDKClientModule, SDKClientModuleInitializer
from ...utils.path import SOURCE_CODE_FOLDER, SOURCE_CODE_PATH
from ...utils.python import get_package_name_canonical
from .templates import CHECKER_JINJA_ENVIRONMENT


class CheckerInitializer(SDKClientModuleInitializer):
    """CheckerInitializer class."""

    @final
    @classmethod
    def _ty_toml_template_file(cls) -> TemplateFile:
        """Get the ty.toml template file.

        Returns:
            The ty.toml template file.
        """
        return TemplateFile(Path("ty.toml"))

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
        sdk_module_cls = Checker
        sdk_module_name = sdk_module_cls.name()
        sdk_module_function = sdk_module_cls.check
        # SCM
        sdk_dagger_module_metadata_git_ref_name = (
            sdk_dagger_module_metadata.git_ref_name
        )
        # GitHub
        github_action = build_github_action(
            sdk_module_name, sdk_module_function, sdk_dagger_module_metadata
        )
        init_context_directory.scm.github_actions_workflows.actions.add(github_action)
        init_context_directory.scm.github_actions_workflows.workflows[
            GitHubWorkflowId.QUALITY
        ].add(
            build_github_workflow_job(
                github_action,
                sdk_dagger_module_metadata_git_ref_name,
                (build_github_workflow_checkout_job(),),
            )
        )
        # GitLab
        gitlab_job = build_gitlab_job(
            sdk_module_name,
            sdk_module_function,
            sdk_dagger_module_metadata_git_ref_name,
        )
        init_context_directory.scm.gitlab_jobs_stages.jobs.add(gitlab_job)
        gitlab_stage_id_quality = GitLabStageId.QUALITY
        init_context_directory.scm.gitlab_jobs_stages.stages[
            gitlab_stage_id_quality
        ].add(build_gitlab_stage_job(gitlab_stage_id_quality, gitlab_job))
        # dependency groups
        init_context_directory.dependency_groups.add(
            sdk_module_cls,
            {
                # https://github.com/astral-sh/ty/releases/tag/0.0.1-alpha.8
                # >= 0.0.1-alpha.8: Add --config-file CLI arg.
                # https://github.com/astral-sh/ty/blob/0.0.1-alpha.8/pyproject.toml#L4
                DistributionPackage("ty", Version("0.0.1-alpha.8"), Version("3.8"))
            },
        )
        return init_context_directory

    @classmethod
    async def _init_directory(  # noqa: PLR0913, PLR0917
        cls,
        init_directory: Directory,
        init_context_directory: SDKClientModuleInitContextDirectory,
        project_metadata: ProjectMetadata,
        scm: SCMType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> Directory:
        """Build the initialization directory.

        Args:
            init_directory: The dagger directory to initialize.
            init_context_directory: SDK module initialization directory context.
            project_metadata: Project metadata.
            scm: Project Source Code Management (SCM) list to be targeted or configured.
            platform: The container platform used for initialization.
            container_security_audit_file: Container security audit file.

        Returns:
            The initialization directory.
        """
        init_directory = await super()._init_directory(
            init_directory,
            init_context_directory,
            project_metadata,
            scm,
            platform,
            container_security_audit_file,
        )
        # py.typed
        package_name_canonical = get_package_name_canonical(project_metadata.name)
        source_code_package_name_canonical_path = (
            SOURCE_CODE_PATH / package_name_canonical
        )
        py_typed_template_mapping = {}
        py_typed_template = Template(
            CHECKER_JINJA_ENVIRONMENT,
            TemplateFile(
                Path("py.typed"),
                output_directory=source_code_package_name_canonical_path,
            ),
            py_typed_template_mapping,
        )
        init_directory = directory_with_new_file(init_directory, py_typed_template)
        # ty.toml
        ty_toml_template_mapping = {
            "project_source_path": SOURCE_CODE_FOLDER,
            "source_code_files_folders": (
                init_context_directory.source_code_files_folders
            ),
        }
        ty_toml_template = Template(
            CHECKER_JINJA_ENVIRONMENT,
            cls._ty_toml_template_file(),
            ty_toml_template_mapping,
        )
        init_directory = directory_with_new_file(init_directory, ty_toml_template)
        return init_directory


@dagger.object_type
class Checker(SDKClientModule):
    """Python SDK checker."""

    @staticmethod
    def _initializer_cls() -> type[CheckerInitializer]:
        """Initializer class.

        Returns:
            The initializer class.
        """
        return CheckerInitializer

    @final
    @classmethod
    async def __check(cls, container: Container) -> None:
        """Check pipeline.

        Args:
            container: Project container.
        """
        initializer = cls._initializer_cls()
        ty_command = cls._build_uv_run_command(
            [
                "ty",
                "check",
                f"--config-file={initializer._ty_toml_template_file().output_path}",
            ]
        )
        await container.with_exec(ty_command).sync()

    @final
    @dagger.function(doc="Run type checks in the project.")
    @dagger.check
    async def check(
        self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
    ) -> None:
        """Run type checks in the project.

        Args:
            platform: The container platform used for initialization.

        Raises:
            dagger.ExecError: If type check execution fails.
        """
        exclude = [".git/"]
        container = await self._exec_container(self.source, exclude, platform)
        await self.__check(container)


sdk_module: Final = Checker
