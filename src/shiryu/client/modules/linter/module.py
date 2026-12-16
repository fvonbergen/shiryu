"""module module."""

import asyncio
import shlex
from enum import StrEnum, unique
from pathlib import Path
from typing import Annotated, Final, final

import dagger
from dagger_clients.core import (
    CacheSharingMode,
    Changeset,
    Container,
    Directory,
    ReturnType,
    core,
)
from packaging.version import Version

from ....base.module import (
    PLATFORM_DAGGER_DEFAULT,
    PlatformDaggerType,
    PlatformType,
    ProjectMetadata,
    SCMType,
)
from ....base.utils.dagger.file import TargetFile
from ....base.utils.dagger.function import SourceType
from ....base.utils.dagger.metadata import DaggerModuleMetadata
from ....base.utils.scm.github import (
    GitHubWorkflowId,
    GitHubWorkflowStepInputParameter,
    build_github_action,
    build_github_workflow_checkout_job,
    build_github_workflow_job,
)
from ....base.utils.scm.gitlab import (
    GitLabStageId,
    GitLabVariable,
    build_gitlab_job,
    build_gitlab_stage_job,
)
from ....base.utils.template import TemplateFile
from ....base.utils.vcs import VCS_PRIMARY_BRANCH, VCS_TARGET_REF
from ...context import DistributionPackage, SDKClientModuleInitContextDirectory
from ...module import ExecutionMode, SDKClientModule, SDKClientModuleInitializer
from ...utils.path import DOCUMENTATION_FOLDER, TESTS_UNIT_PATH
from ...utils.toml.cchk import CchkToml
from ...utils.toml.pymarkdown import PyMarkdownToml
from ...utils.toml.ruff import RuffToml
from ..tester.module import TESTS_PYTHON_FILES

SOURCE_CODE_LINE_LENGTH: Final = 88
DOC_LINE_LENGTH: Final = 100


@dagger.enum_type
@final
@unique
class CommitScope(StrEnum):
    """CommitScope options."""

    BASE = "base"
    BRANCH = "branch"
    LAST = "last"


CommitScopeDaggerType = Annotated[
    CommitScope, dagger.Doc("Commit scope for resolving the commit range")
]
COMMIT_SCOPE_DAGGER_DEFAULT: Final = CommitScope.BRANCH


class LinterInitializer(SDKClientModuleInitializer):
    """LinterInitializer class."""

    @final
    @staticmethod
    def _ruff_cache_folder() -> str:
        """Get the linter cache folder.

        Returns:
            The linter cache folder.
        """
        return ".ruff_cache"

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
        sdk_module_cls = Linter
        sdk_module_name = sdk_module_cls.name()
        sdk_module_function_lint_code = sdk_module_cls.lint_code
        sdk_module_function_lint_documentation = sdk_module_cls.lint_documentation
        sdk_module_function_lint_vcs = sdk_module_cls.lint_vcs
        # VCS
        # exclude files folders
        init_context_directory.vcs.exclude_files_folders.add(
            f"/{cls._ruff_cache_folder()}/"
        )
        # SCM
        # GitHub
        dagger_target_version = sdk_dagger_module_metadata.target_version
        github_action_linter_lint_code = build_github_action(
            sdk_module_name, sdk_module_function_lint_code, dagger_target_version
        )
        github_action_linter_lint_documentation = build_github_action(
            sdk_module_name,
            sdk_module_function_lint_documentation,
            dagger_target_version,
        )
        github_action_linter_lint_vcs = build_github_action(
            sdk_module_name, sdk_module_function_lint_vcs, dagger_target_version
        )
        init_context_directory.scm.github_actions_workflows.actions.update(
            {
                github_action_linter_lint_code,
                github_action_linter_lint_documentation,
                github_action_linter_lint_vcs,
            }
        )
        pre_steps = (build_github_workflow_checkout_job(),)
        init_context_directory.scm.github_actions_workflows.workflows[
            GitHubWorkflowId.QUALITY
        ].update(
            {
                build_github_workflow_job(github_action_linter_lint_code, pre_steps),
                build_github_workflow_job(
                    github_action_linter_lint_documentation, pre_steps
                ),
                build_github_workflow_job(
                    github_action_linter_lint_vcs,
                    (
                        build_github_workflow_checkout_job(
                            (GitHubWorkflowStepInputParameter("fetch-depth", "0"),)
                        ),
                    ),
                ),
            }
        )
        # GitLab
        gitlab_job_linter_lint_code = build_gitlab_job(
            sdk_module_name, sdk_module_function_lint_code
        )
        gitlab_job_linter_lint_documentation = build_gitlab_job(
            sdk_module_name, sdk_module_function_lint_documentation
        )
        gitlab_job_linter_lint_vcs = build_gitlab_job(
            sdk_module_name,
            sdk_module_function_lint_vcs,
            variables=(
                GitLabVariable("GIT_STRATEGY", "fetch"),
                GitLabVariable("GIT_DEPTH", "0"),
            ),
            pre_script=(
                # Define the pre-script for GitLab jobs to fetch the main branch to
                # ensure the target branch can be checked out correctly and run
                # correctly the uv lint vcs history check.
                f"git fetch origin +{VCS_PRIMARY_BRANCH}:{VCS_TARGET_REF} || true",
                # Also ensures that the GitLab job has the correct branch context before
                # executing any scripts. Gitlab CI  doesn't ensure that the job is
                # running on the correct branch, and it detaches the HEAD by default.
                'TARGET_BRANCH="${CI_MERGE_REQUEST_SOURCE_BRANCH_NAME:-$CI_COMMIT_BRANCH}"',
                'if [ -n "$TARGET_BRANCH" ]; '
                'then git checkout -B "$TARGET_BRANCH" "$CI_COMMIT_SHA"; '
                "fi",
            ),
        )
        init_context_directory.scm.gitlab_jobs_stages.jobs.update(
            {
                gitlab_job_linter_lint_code,
                gitlab_job_linter_lint_documentation,
                gitlab_job_linter_lint_vcs,
            }
        )
        gitlab_stage_id_quality = GitLabStageId.QUALITY
        init_context_directory.scm.gitlab_jobs_stages.stages[
            gitlab_stage_id_quality
        ].update(
            {
                build_gitlab_stage_job(
                    gitlab_stage_id_quality, gitlab_job_linter_lint_code
                ),
                build_gitlab_stage_job(
                    gitlab_stage_id_quality, gitlab_job_linter_lint_documentation
                ),
                build_gitlab_stage_job(
                    gitlab_stage_id_quality, gitlab_job_linter_lint_vcs
                ),
            }
        )
        # dependency groups
        init_context_directory.dependency_groups.add(
            sdk_module_cls,
            {
                # https://github.com/commit-check/commit-check/releases/tag/v2.0.0
                # >= 2.0.0: Configuration Migration and Removed Features
                # https://github.com/commit-check/commit-check/blob/v2.0.0/pyproject.toml#L14
                DistributionPackage("commit-check", Version("2.0.0"), Version("3.9")),
                # https://pymarkdown.readthedocs.io/en/latest/changelog/#version-0932-2025-08-12
                # >= 0.9.32: added support for --enable-extensions to the command line
                #   and API
                # https://github.com/jackdewinter/pymarkdown/blob/v0.9.32/setup.py#L90
                DistributionPackage("pymarkdownlnt", Version("0.9.32"), Version("3.9")),
                # https://github.com/astral-sh/ruff/blob/main/changelogs/0.1.x.md#012
                # >= 0.1.2: New ruff format command
                # https://github.com/astral-sh/ruff/blob/v0.1.2/pyproject.toml#L11
                DistributionPackage("ruff", Version("0.1.2"), Version("3.7")),
            },
        )
        return init_context_directory

    @final
    @classmethod
    def _cchk_toml_template_file(cls) -> TemplateFile:
        """cchk.toml template file.

        Returns:
            The cchk.toml template file.
        """
        return TemplateFile(Path("cchk.toml"))

    @final
    @classmethod
    def _ruff_toml_template_file(cls) -> TemplateFile:
        """ruff.toml template file.

        Returns:
            The ruff.toml template file.
        """
        return TemplateFile(Path("ruff.toml"))

    @final
    @classmethod
    def _pymarkdown_toml_template_file(cls) -> TemplateFile:
        """.pymarkdown.toml template file.

        Returns:
            The .pymarkdown.toml template file.
        """
        return TemplateFile(Path(".pymarkdown.toml"))

    @classmethod
    async def _init_directory(  # noqa: PLR0913, PLR0917
        cls,
        init_directory: Directory,
        init_context_directory: SDKClientModuleInitContextDirectory,
        project_metadata: ProjectMetadata,
        scm: SCMType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
        source: SourceType,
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
        init_directory = await super()._init_directory(
            init_directory,
            init_context_directory,
            project_metadata,
            scm,
            platform,
            container_security_audit_file,
            source,
        )
        # cchk.toml
        cchk_toml_path = str(cls._cchk_toml_template_file().output_path)
        cchk_toml = CchkToml.build()
        if await source.exists(cchk_toml_path):
            existing_cchk_toml = CchkToml.from_string(
                await source.file(cchk_toml_path).contents()
            )
            try:
                existing_cchk_toml.merge(cchk_toml)
            except ValueError as exc:
                msg = f"Cannot merge {cchk_toml_path}: {exc}"
                raise ValueError(msg) from exc
            cchk_toml = existing_cchk_toml
        init_directory = init_directory.with_new_file(
            cchk_toml_path, cchk_toml.to_string()
        )
        # ruff.toml
        ruff_toml_path = str(cls._ruff_toml_template_file().output_path)
        ruff_toml = RuffToml.build(
            cls._ruff_cache_folder(),
            SOURCE_CODE_LINE_LENGTH,
            f"{TESTS_UNIT_PATH}/**/{TESTS_PYTHON_FILES}",
        )
        if await source.exists(ruff_toml_path):
            existing_ruff_toml = RuffToml.from_string(
                await source.file(ruff_toml_path).contents()
            )
            try:
                existing_ruff_toml.merge(ruff_toml)
            except ValueError as exc:
                msg = f"Cannot merge {ruff_toml_path}: {exc}"
                raise ValueError(msg) from exc
            ruff_toml = existing_ruff_toml
        init_directory = init_directory.with_new_file(
            ruff_toml_path, ruff_toml.to_string()
        )
        # .pymarkdown.toml
        pymarkdown_toml_path = str(cls._pymarkdown_toml_template_file().output_path)
        pymarkdown_toml = PyMarkdownToml.build(DOC_LINE_LENGTH)
        if await source.exists(pymarkdown_toml_path):
            existing_pymarkdown_toml = PyMarkdownToml.from_string(
                await source.file(pymarkdown_toml_path).contents()
            )
            try:
                existing_pymarkdown_toml.merge(pymarkdown_toml)
            except ValueError as exc:
                msg = f"Cannot merge {pymarkdown_toml_path}: {exc}"
                raise ValueError(msg) from exc
            pymarkdown_toml = existing_pymarkdown_toml
        init_directory = init_directory.with_new_file(
            pymarkdown_toml_path, pymarkdown_toml.to_string()
        )
        return init_directory


@dagger.object_type
class Linter(SDKClientModule):
    """Python SDK linter."""

    @staticmethod
    def _initializer_cls() -> type[LinterInitializer]:
        """Initializer class.

        Returns:
            The initializer class.
        """
        return LinterInitializer

    @final
    @classmethod
    async def __lint_fix_code(cls, container: Container, fix: bool) -> Changeset:
        """Lint or fix code pipeline.

        Args:
            container: Project container.
            fix: Whether to fix the project files or not.

        Returns:
            Changeset between the project directory before and after running commands.
        """
        initializer = cls._initializer_cls()
        ruff_cache_folder = initializer._ruff_cache_folder()
        container = container.with_mounted_cache(
            ruff_cache_folder,
            core().cache_volume("shiryu-ruff"),
            sharing=CacheSharingMode.LOCKED,
        )
        ruff_toml_file_name = initializer._ruff_toml_template_file().output_path
        ruff_check_command = cls._build_uv_run_command(
            ["ruff", "check", "--show-fixes", f"--config={ruff_toml_file_name}", "."]
        )
        ruff_format_command = cls._build_uv_run_command(
            ["ruff", "format", f"--config={ruff_toml_file_name}", "."]
        )
        expect_check = ReturnType.SUCCESS
        if fix:
            expect_check = ReturnType.ANY
            ruff_check_command = [*ruff_check_command, "--fix"]
        else:
            ruff_format_command = [*ruff_format_command, "--diff"]
        # Diff directories before and after command.
        initial_dir = container.directory(".")
        executed_container = container.with_exec(
            ruff_check_command, expect=expect_check
        ).with_exec(ruff_format_command)
        modified_dir = executed_container.directory(".")
        return await modified_dir.changes(initial_dir).sync()

    @final
    @classmethod
    async def __lint_fix_documentation(
        cls, container: Container, fix: bool
    ) -> Changeset:
        """Lint or fix documentation pipeline.

        Args:
            container: Project container.
            fix: Whether to fix the project files or not.

        Returns:
            Changeset between the project directory before and after running commands.
        """
        initializer = cls._initializer_cls()
        _pymarkdown_toml_file_name = (
            initializer._pymarkdown_toml_template_file().output_path
        )
        pymarkdown_command = cls._build_uv_run_command(
            [
                "pymarkdown",
                "--strict-config",
                f"--config={_pymarkdown_toml_file_name}",
                "--enable-extensions=front-matter,markdown-tables",
            ]
        )
        expect_check = ReturnType.SUCCESS
        if fix:
            expect_check = ReturnType.ANY
            pymarkdown_command = [*pymarkdown_command, "fix"]
        else:
            pymarkdown_command = [*pymarkdown_command, "scan"]
        pymarkdown_command = [
            *pymarkdown_command,
            "--recurse",
            str(initializer._readme_md_template_file().output_path),
            f"{DOCUMENTATION_FOLDER}/",
        ]
        # Diff directories before and after command.
        initial_dir = container.directory(".")
        executed_container = container.with_exec(
            pymarkdown_command, expect=expect_check
        )
        modified_dir = executed_container.directory(".")
        return await modified_dir.changes(initial_dir).sync()

    @final
    @classmethod
    async def __lint_vcs(
        cls, container: Container, commit_scope: CommitScope, fix: bool
    ) -> Changeset:
        """Lint VCS pipeline.

        Args:
            container: Project container.
            commit_scope: Commit scope for resolving the commit range.
            fix: Whether to fix the project commits or not.
        """
        initializer = cls._initializer_cls()
        cchk_toml_file_name = initializer._cchk_toml_template_file().output_path
        commit_check_config = [
            "commit-check",
            "--no-banner",
            f"--config={cchk_toml_file_name}",
        ]
        commit_check_lint_command = cls._build_uv_run_command(
            [
                *commit_check_config,
                "--message",
                "--author-name",
                "--author-email",
                "--compact",
            ],
            execution_mode=ExecutionMode.SCRIPT,
        )
        commit_check_fix_command = cls._build_uv_run_command(
            [
                *commit_check_config,
                "--message",
            ],
            execution_mode=ExecutionMode.SCRIPT,
        )
        commit_check_bash_script = rf"""
set -euo pipefail

COMMIT_SCOPE="${{1:-last}}"
BASE_BRANCH="${{2:-main}}"
FIX="${{3:-false}}"

case "$COMMIT_SCOPE" in
  last)
    # Only the most recent commit (handles single-commit repos safely)
    if git rev-parse --verify HEAD~1 >/dev/null 2>&1; then
      RANGE="HEAD~1..HEAD"
    else
      RANGE="HEAD"
    fi
    ;;
  branch)
    # Commits from HEAD back to the nearest reachable version tag (e.g., v1.2.3)
    # vX.Y.Z excluding prereleases/suffixes like -rc1 or +build
    LATEST_TAG="$(
      git describe --tags --abbrev=0 \
        --match 'v[0-9]*.[0-9]*.[0-9]*' \
        --exclude '*-*' \
        --exclude '*+*' \
        HEAD 2>/dev/null || true
    )"
    if [ -n "$LATEST_TAG" ]; then
      RANGE="${{LATEST_TAG}}..HEAD"
    else
      RANGE="HEAD"
    fi
    ;;
  base)
    # Commits on HEAD against BASE_BRANCH
    if ! git rev-parse --verify "$BASE_BRANCH" >/dev/null 2>&1; then
      echo "Error: base branch '$BASE_BRANCH' does not exist in repository." >&2
      exit 1
    fi
    RANGE="${{BASE_BRANCH}}..HEAD"
    ;;
  *)
    echo "Error: invalid COMMIT_SCOPE '$COMMIT_SCOPE' ('last', 'branch', 'base')." >&2
    exit 1
    ;;
esac

COMMITS="$(git rev-list --no-merges "$RANGE")"

if [ -z "$COMMITS" ]; then
  echo "No commits found for scope '$COMMIT_SCOPE' (range: $RANGE)."
  exit 0
fi

tmp_msg="$(mktemp)"
trap 'rm -f "$tmp_msg"' EXIT

status=0
echo "Checking commits for scope='$COMMIT_SCOPE' (range='$RANGE'):"
for sha in $COMMITS; do
  if ! {shlex.join(commit_check_lint_command)} --rev "$sha"; then
    msg="$(git log -1 --format=%B "$sha")"
    printf '  -> %s\n%s\n' "$sha" "$msg"

    if [ "$FIX" = "true" ]; then
      printf '%s' "$msg" > "$tmp_msg"
      if {shlex.join(commit_check_fix_command)} "$tmp_msg"; then
        printf '  [suggested fix for %s]\n%s\n' "$sha" "$(cat "$tmp_msg")"
      else
        printf '  [auto-fix failed for %s]\n' "$sha" >&2
        status=1
      fi
    else
      status=1
    fi
  fi
done

exit $status
"""
        # Diff directories before and after command.
        initial_dir = container.directory(".")
        executed_container = container.with_exec(
            [
                "bash",
                "-c",
                commit_check_bash_script,
                "_",
                commit_scope.value,
                VCS_PRIMARY_BRANCH,
                str(fix).lower(),
            ]
        )
        (_, changeset) = await asyncio.gather(
            container.with_exec(
                cls._build_uv_run_command(
                    [*commit_check_config, "--branch"],
                    execution_mode=ExecutionMode.SCRIPT,
                )
            ).sync(),
            executed_container.directory(".").changes(initial_dir).sync(),
        )
        return changeset

    @final
    @dagger.function(doc="Run code linter analysis in the project.")
    @dagger.check
    async def lint_code(
        self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
    ) -> None:
        """Run code linter analysis in the project.

        Args:
            platform: The container platform.

        Raises:
            dagger.ExecError: If linter execution fails.
        """
        exclude = [".git/"]
        container = await self._exec_container(self.source, exclude, platform)
        await self.__lint_fix_code(container, False)

    @final
    @dagger.function(doc="Run code linter fixes in the project.")
    async def fix_code(
        self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
    ) -> Changeset:
        """Run code linter fixes in the project.

        Args:
            platform: The container platform.

        Returns:
            Changeset with linter fixes applied.

        Raises:
            dagger.ExecError: If linter fix execution fails.
        """
        exclude = [".git/"]
        container = await self._exec_container(self.source, exclude, platform)
        return await self.__lint_fix_code(container, True)

    @final
    @dagger.function(doc=("Run documentation linter analysis in the project."))
    @dagger.check
    async def lint_documentation(
        self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
    ) -> None:
        """Run documentation linter analysis in the project.

        Args:
            platform: The container platform.

        Raises:
            dagger.ExecError: If VCS linter execution fails.
        """
        exclude = [".git/"]
        container = await self._exec_container(self.source, exclude, platform)
        await self.__lint_fix_documentation(container, False)

    @final
    @dagger.function(doc=("Run documentation linter fixes in the project."))
    async def fix_documentation(
        self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
    ) -> Changeset:
        """Run documentation linter fixes in the project.

        Args:
            platform: The container platform.

        Raises:
            dagger.ExecError: If VCS linter execution fails.
        """
        exclude = [".git/"]
        container = await self._exec_container(self.source, exclude, platform)
        return await self.__lint_fix_documentation(container, True)

    @final
    @dagger.function(doc="Run VCS linter analysis in the project.")
    @dagger.check
    async def lint_vcs(
        self,
        *,
        commit_scope: CommitScopeDaggerType = COMMIT_SCOPE_DAGGER_DEFAULT,
        platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT,
    ) -> None:
        """Run VCS linter analysis in the project.

        Args:
            commit_scope: Commit scope for resolving the commit range.
            platform: The container platform.

        Raises:
            dagger.ExecError: If VCS linter execution fails.
        """
        exclude = []
        container = await self._exec_container(self.source, exclude, platform)
        await self.__lint_vcs(container, commit_scope, False)

    @final
    @dagger.function(doc="Run VCS linter fixes in the project.")
    async def fix_vcs(
        self,
        *,
        commit_scope: CommitScopeDaggerType = COMMIT_SCOPE_DAGGER_DEFAULT,
        platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT,
    ) -> Changeset:
        """Run VCS linter fixes in the project.

        Args:
            commit_scope: Commit scope for resolving the commit range.
            platform: The container platform.

        Raises:
            dagger.ExecError: If VCS linter execution fails.
        """
        exclude = []
        container = await self._exec_container(self.source, exclude, platform)
        return await self.__lint_vcs(container, commit_scope, True)


sdk_module: Final = Linter
