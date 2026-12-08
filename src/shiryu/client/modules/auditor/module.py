"""module module."""

from typing import Final, final

import dagger
from packaging.version import Version

from ....base.module import PLATFORM_DAGGER_DEFAULT, PlatformDaggerType, ProjectMetadata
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


class AuditorInitializer(SDKClientModuleInitializer):
    """AuditorInitializer class."""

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
        sdk_module_cls = Auditor
        sdk_module_name = sdk_module_cls.name()
        sdk_module_function = sdk_module_cls.audit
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
                # https://github.com/astral-sh/uv/releases/tag/0.11.0
                # >= 0.11.0: New uv audit command
                # https://github.com/astral-sh/uv/blob/0.11.0/pyproject.toml#L10
                DistributionPackage("uv", Version("0.11.0"), Version("3.8"))
            },
        )
        return init_context_directory


@dagger.object_type
class Auditor(SDKClientModule):
    """Python SDK Security Auditor."""

    @staticmethod
    def _initializer_cls() -> type[AuditorInitializer]:
        """Initializer class.

        Returns:
            The initializer class.
        """
        return AuditorInitializer

    @final
    @dagger.function(doc="Run security audit analysis in the project.")
    @dagger.check
    async def audit(
        self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
    ) -> None:
        """Run security audit analysis in the project.

        Args:
            platform: The container platform.

        Raises:
            dagger.ExecError: If security audit execution fails.
        """
        initializer = self._initializer_cls()
        exclude = [".git/"]
        container = await self._exec_container(self.source, exclude, platform)
        uv_audit_command = self._build_uv_run_command([*initializer._uv_cmd(), "audit"])
        await container.with_exec(uv_audit_command).sync()


sdk_module: Final = Auditor
