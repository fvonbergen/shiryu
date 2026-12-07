"""module module."""

from configparser import ConfigParser
from pathlib import Path, PurePosixPath
from typing import Annotated, Final, final

import dagger
from dagger_clients.core import Container, Directory, ReturnType, core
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
from ...utils.path import SOURCE_CODE_FOLDER, TESTS_FOLDER, TESTS_UNIT_PATH
from ..checker.module import Checker
from .templates import TESTER_JINJA_ENVIRONMENT

TESTS_PYTHON_FILES: Final = "test_*.py"

OptionalKeywordType = str | None
OptionalKeywordDaggerType = Annotated[
    OptionalKeywordType, dagger.Doc("Run tests that match substring expression")
]
OPTIONAL_KEYWORD_DAGGER_DEFAULT: Final = None


class TesterInitializer(SDKClientModuleInitializer):
    """TesterInitializer class."""

    @final
    @staticmethod
    def _coverage_file_name() -> str:
        """Get the coverage file name.

        Returns:
            The coverage file name.
        """
        return "coverage.xml"

    @final
    @classmethod
    def _pytest_unit_ini_template_file(cls) -> TemplateFile:
        """pytest.ini template file.

        Returns:
            The pytest.ini template file.
        """
        return TemplateFile(
            Path("pytest.ini"), output_file_name=PurePosixPath("pytest.unit.ini")
        )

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
        sdk_module_cls = Tester
        sdk_module_name = sdk_module_cls.name()
        sdk_module_function = sdk_module_cls.unit_report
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
        tests_code_dependencies = {
            # https://github.com/pytest-dev/pytest-asyncio/releases/tag/v0.24.0
            # https://pytest-asyncio.readthedocs.io/en/stable/reference/changelog.html#id67
            # >= 0.24.0: Added the asyncio_default_fixture_loop_scope configuration
            #   option
            # https://github.com/pytest-dev/pytest-asyncio/blob/v0.24.0/setup.cfg#L38
            DistributionPackage("pytest-asyncio", Version("0.24.0"), Version("3.8")),
            # https://docs.pytest.org/en/stable/changelog.html#pytest-7-4-0-2023-06-23
            # >= 7.4.0: Enhanced the CLI flag for -c to now include --config-file.
            # https://github.com/pytest-dev/pytest/blob/7.4.0/pyproject.toml
            DistributionPackage("pytest", Version("7.4.0"), Version("0.0")),
        }
        init_context_directory.dependency_groups.add(
            sdk_module_cls,
            tests_code_dependencies
            | {
                # https://pytest-cov.readthedocs.io/en/latest/changelog.html#id141
                # >= 2.3.0: Add support for specifying output location for html, xml,
                #   and annotate report.
                # https://github.com/pytest-dev/pytest-cov/blob/v2.3.0/setup.py#L107
                DistributionPackage("pytest-cov", Version("2.3.0"), Version("2.6")),
                # https://pytest-xdist.readthedocs.io/en/latest/changelog.html#pytest-xdist-1-18-0-2017-06-26
                # >= 1.18.0: Add long option --numprocesses as alternative for -n.
                # https://github.com/pytest-dev/pytest-xdist/blob/v1.18.0/pyproject.toml
                DistributionPackage(
                    "pytest-xdist[psutil]", Version("1.18.0"), Version("0.0")
                ),
            },
        )
        init_context_directory.dependency_groups.add(Checker, tests_code_dependencies)
        # source code files folders
        init_context_directory.source_code_files_folders.add(TESTS_FOLDER)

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
        tests_unit_path_str = str(TESTS_UNIT_PATH)
        _coveragerc_template_file = TemplateFile(Path(".coveragerc"))
        # pytest.unit.ini
        pytest_unit_init_template_mapping = {
            "python_files": TESTS_PYTHON_FILES,
            "coveragerc_path": str(_coveragerc_template_file.output_path),
            "pythonpath": (SOURCE_CODE_FOLDER, TESTS_FOLDER),
            "tests_path": tests_unit_path_str,
        }
        pytest_unit_ini_template = Template(
            TESTER_JINJA_ENVIRONMENT,
            cls._pytest_unit_ini_template_file(),
            pytest_unit_init_template_mapping,
        )
        init_directory = directory_with_new_file(
            init_directory, pytest_unit_ini_template
        )
        # .coveragerc
        _coveragerc_template_mapping = {
            "source_path": SOURCE_CODE_FOLDER,
            "coverage_file_path": cls._coverage_file_name(),
        }
        _coveragerc_template = Template(
            TESTER_JINJA_ENVIRONMENT,
            _coveragerc_template_file,
            _coveragerc_template_mapping,
        )
        init_directory = directory_with_new_file(init_directory, _coveragerc_template)
        # <tests>/<tests_unit>/
        init_directory = init_directory.with_directory(
            tests_unit_path_str, core().directory()
        )
        return init_directory


@dagger.object_type
class Tester(SDKClientModule):
    """Python SDK tester."""

    @staticmethod
    def _initializer_cls() -> type[TesterInitializer]:
        """Initializer class.

        Returns:
            The initializer class.
        """
        return TesterInitializer

    @final
    @classmethod
    async def __unit(
        cls, container: Container, keyword: OptionalKeywordType
    ) -> Container:
        """Unit test pipeline.

        Args:
            container: Project container.
            keyword: Run tests that match substring expression.

        Returns:
            A container with the project test command executed.
        """
        initializer = cls._initializer_cls()
        # Check that there is at last one test file.
        config = ConfigParser()
        pytest_unit_ini_output_path = (
            initializer._pytest_unit_ini_template_file().output_path
        )
        pytest_unit_ini_file_contents = await container.file(
            str(pytest_unit_ini_output_path)
        ).contents()
        config.read_string(pytest_unit_ini_file_contents)
        tests_unit_extension = config["pytest"]["python_files"]
        tests_unit_files = await container.directory(str(TESTS_UNIT_PATH)).glob(
            f"**/{tests_unit_extension}"
        )
        is_tests_unit_files = len(tests_unit_files) != 0
        expect = ReturnType.SUCCESS if is_tests_unit_files else ReturnType.FAILURE
        pytest_command = cls._build_uv_run_command(
            ["pytest", f"--config-file={pytest_unit_ini_output_path}"]
        )
        if keyword:
            pytest_command.extend([f"-k={keyword}", "--cov-fail-under=0"])
        return container.with_exec(pytest_command, expect=expect)

    @final
    @dagger.function(doc="Run unit tests and return a report for the project.")
    async def unit_report(
        self,
        *,
        keyword: OptionalKeywordDaggerType = OPTIONAL_KEYWORD_DAGGER_DEFAULT,
        platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT,
    ) -> str:
        """Run unit tests and return a report for the project.

        Args:
            keyword: Run tests that match substring expression.
            platform: The container platform.

        Returns:
            Output stdout from running unit tests.

        Raises:
            dagger.ExecError: If unit test execution fails.
        """
        exclude = [".git/"]
        container = await self._exec_container(self.source, exclude, platform)
        container = await self.__unit(container, keyword)
        return await container.stdout()

    @final
    @dagger.function(doc="Run unit tests in the project.")
    @dagger.check
    async def unit(
        self,
        *,
        keyword: OptionalKeywordDaggerType = OPTIONAL_KEYWORD_DAGGER_DEFAULT,
        platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT,
    ) -> None:
        """Run unit tests in the project.

        Args:
            keyword: Run tests that match substring expression.
            platform: The container platform.

        Raises:
            dagger.ExecError: If unit test execution fails.
        """
        exclude = [".git/"]
        container = await self._exec_container(self.source, exclude, platform)
        container = await self.__unit(container, keyword)
        await container.sync()


sdk_module: Final = Tester
