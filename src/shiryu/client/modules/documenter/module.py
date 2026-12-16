"""module module."""

from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Annotated, Final, final

import dagger
from dagger_clients.core import Container, Directory, Service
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
from ....base.utils.dagger.function import SourceType
from ....base.utils.dagger.metadata import DaggerModuleMetadata
from ....base.utils.scm.github import (
    GitHubJobEnvironment,
    GitHubWorkflowId,
    GitHubWorkflowJobStep,
    GitHubWorkflowStepInputParameter,
    build_github_action,
    build_github_workflow_checkout_job,
    build_github_workflow_job,
)
from ....base.utils.scm.gitlab import (
    GitLabArtifacts,
    GitLabJobEnvironmentId,
    GitLabStageId,
    GitLabStageJob,
    build_gitlab_job,
    build_gitlab_stage_job,
    build_gitlab_stage_name,
)
from ....base.utils.template import Template, TemplateFile
from ...context import DistributionPackage, SDKClientModuleInitContextDirectory
from ...module import SDKClientModule, SDKClientModuleInitializer
from ...utils.path import (
    DOCUMENTATION_FOLDER,
    DOCUMENTATION_PATH,
    SOURCE_CODE_FOLDER,
    SOURCE_CODE_PATH,
)
from ...utils.python import get_package_name_canonical
from ...utils.toml.zensical import ZensicalSettings, ZensicalToml
from ..linter.module import SOURCE_CODE_LINE_LENGTH
from .templates import DOCUMENTER_JINJA_ENVIRONMENT

DOCSTRING_CODE_LINE_LENGTH: Final = SOURCE_CODE_LINE_LENGTH
# PINNED: upload-pages-artifact action version (2026/11/22)
UPLOAD_PAGES_ARTIFACT_ACTION_VERSION: Final = Version("5.0.0")
# PINNED: deploy-pages action version (2026/11/22)
DEPLOY_PAGES_ACTION_VERSION: Final = Version("5.0.1")
DEPLOY_PAGES_ACTION_ID: Final = "deploy_to_github_pages"
GITHUB_PAGES_ENVIRONMENT: Final = GitHubJobEnvironment(
    "github-pages", f"${{{{ steps.{DEPLOY_PAGES_ACTION_ID}.outputs.page_url }}}}"
)

SITE_FOLDER: Final = "site"
SITE_PATH: Final = PurePosixPath(SITE_FOLDER)

PortType = int
PortDaggerType = Annotated[PortType, dagger.Doc("Service port")]
PORT_DAGGER_DEFAULT: Final = 8000


@final
@dataclass(frozen=True, slots=True)
class NavItem:
    """Represents a single navigation menu item.

    Attributes:
        title: The display text for the navigation link.
        url: The destination URL or path for the navigation link.
    """

    title: str
    url: str


class DocumenterInitializer(SDKClientModuleInitializer):
    """DocumenterInitializer class."""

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
        sdk_module_cls = Documenter
        sdk_module_name = sdk_module_cls.name()
        sdk_module_function = sdk_module_cls.build
        export_path = SITE_PATH
        # VCS
        # exclude files folders
        init_context_directory.vcs.exclude_files_folders.add(f"/{SITE_PATH}/")
        # SCM
        # GitHub
        github_action = build_github_action(
            sdk_module_name,
            sdk_module_function,
            sdk_dagger_module_metadata.target_version,
            export_path=export_path,
        )
        init_context_directory.scm.github_actions_workflows.actions.add(github_action)
        pre_steps = (build_github_workflow_checkout_job(),)
        init_context_directory.scm.github_actions_workflows.workflows[
            GitHubWorkflowId.QUALITY
        ].add(build_github_workflow_job(github_action, pre_steps))
        init_context_directory.scm.github_actions_workflows.workflows[
            GitHubWorkflowId.DEPLOY
        ].add(
            build_github_workflow_job(
                github_action,
                pre_steps,
                job_environment=GITHUB_PAGES_ENVIRONMENT,
                post_steps=(
                    GitHubWorkflowJobStep(
                        "upload_artifact",
                        "Upload artifact",
                        f"actions/upload-pages-artifact@v{UPLOAD_PAGES_ARTIFACT_ACTION_VERSION}",
                        (GitHubWorkflowStepInputParameter("path", f"{SITE_PATH}/"),),
                    ),
                    GitHubWorkflowJobStep(
                        DEPLOY_PAGES_ACTION_ID,
                        "Deploy to GitHub pages",
                        f"actions/deploy-pages@v{DEPLOY_PAGES_ACTION_VERSION}",
                        (),
                    ),
                ),
                permissions=(
                    ("contents", "read"),
                    ("pages", "write"),
                    ("id-token", "write"),
                ),
            ),
        )
        # GitLab
        gitlab_documentation_folder_output = "public"
        gitlab_job = build_gitlab_job(
            sdk_module_name,
            sdk_module_function,
            export_path=export_path,
            post_script=(
                f"mkdir {gitlab_documentation_folder_output}",
                f"cp --recursive {SITE_PATH}/* {gitlab_documentation_folder_output}/",
            ),
            artifacts=GitLabArtifacts(paths=(gitlab_documentation_folder_output,)),
        )
        init_context_directory.scm.gitlab_jobs_stages.jobs.add(gitlab_job)
        gitlab_stage_id_quality = GitLabStageId.QUALITY
        init_context_directory.scm.gitlab_jobs_stages.stages[
            gitlab_stage_id_quality
        ].add(build_gitlab_stage_job(gitlab_stage_id_quality, gitlab_job))
        gitlab_stage_id_deploy = GitLabStageId.DEPLOY
        gitlab_stage_deploy = GitLabStageId.DEPLOY.value
        gitlab_job_environment_production = GitLabJobEnvironmentId.PRODUCTION.value
        init_context_directory.scm.gitlab_jobs_stages.stages[
            gitlab_stage_id_deploy
        ].update(
            {
                build_gitlab_stage_job(
                    gitlab_stage_id_deploy,
                    gitlab_job,
                    environment=gitlab_job_environment_production,
                ),
                GitLabStageJob(
                    "pages",
                    gitlab_stage_deploy.name,
                    (build_gitlab_stage_name(gitlab_stage_id_deploy, gitlab_job),),
                    gitlab_stage_deploy.rules,
                    script=('echo "Deploying site"',),
                    environment=gitlab_job_environment_production,
                    artifacts=GitLabArtifacts((gitlab_documentation_folder_output,)),
                ),
            }
        )
        # dependency groups
        init_context_directory.dependency_groups.add(
            sdk_module_cls,
            {
                # https://github.com/mkdocstrings/python/releases/tag/1.11.0
                # >= 1.11.0: Hook into autorefs to provide context around cross-ref
                #   errors
                # https://github.com/mkdocstrings/python/blob/1.11.0/pyproject.toml#L11
                DistributionPackage(
                    "mkdocstrings-python", Version("1.11.0"), Version("3.8")
                ),
                # https://github.com/zensical/zensical/releases/tag/v0.0.66
                # >= 0.0.66: Support api-autonav plugin
                # https://github.com/zensical/zensical/blob/v0.0.66/pyproject.toml#L37
                DistributionPackage("zensical", Version("0.0.66"), Version("3.10")),
            },
        )

        return init_context_directory

    @final
    @classmethod
    def _zensical_toml_template_file(cls) -> TemplateFile:
        """zensical.toml template file.

        Returns:
            The zensical.toml template file.
        """
        return TemplateFile(Path("zensical.toml"))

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
        # <documentation>/**/index.md
        index_md_file_path = PurePosixPath("index.md")
        # <documentation>/index.md
        documentation_md_template_mapping = {}
        documentation_md_template = Template(
            DOCUMENTER_JINJA_ENVIRONMENT,
            TemplateFile(
                Path("documentation.md"),
                output_directory=DOCUMENTATION_PATH,
                output_file_name=index_md_file_path,
            ),
            documentation_md_template_mapping,
        )
        init_directory = directory_with_new_file(
            init_directory, documentation_md_template
        )
        # <documentation>/explanation/index.md
        explanation_title = "Explanation"
        explanation_path = PurePosixPath("explanation")
        explanation_md_template_mapping = {"title": explanation_title}
        explanation_md_template = Template(
            DOCUMENTER_JINJA_ENVIRONMENT,
            TemplateFile(
                Path("explanation.md"),
                output_directory=DOCUMENTATION_PATH / explanation_path,
                output_file_name=index_md_file_path,
            ),
            explanation_md_template_mapping,
        )
        init_directory = directory_with_new_file(
            init_directory, explanation_md_template
        )
        # <documentation>/how-to-guides/index.md
        how_to_guides_title = "How-To Guides"
        how_to_guides_path = PurePosixPath("how-to-guides")
        how_to_guides_md_template_mapping = {"title": how_to_guides_title}
        how_to_guides_md_template = Template(
            DOCUMENTER_JINJA_ENVIRONMENT,
            TemplateFile(
                Path("how_to_guides.md"),
                output_directory=DOCUMENTATION_PATH / how_to_guides_path,
                output_file_name=index_md_file_path,
            ),
            how_to_guides_md_template_mapping,
        )
        init_directory = directory_with_new_file(
            init_directory, how_to_guides_md_template
        )
        # <documentation>/reference/index.md
        reference_title = "Reference"
        reference_path = PurePosixPath("reference")
        reference_md_template_mapping = {"title": reference_title}
        reference_md_template = Template(
            DOCUMENTER_JINJA_ENVIRONMENT,
            TemplateFile(
                Path("reference.md"),
                output_directory=DOCUMENTATION_PATH / reference_path,
                output_file_name=index_md_file_path,
            ),
            reference_md_template_mapping,
        )
        init_directory = directory_with_new_file(init_directory, reference_md_template)
        # <documentation>/reference/api-reference/index.md
        api_reference_title = "API Reference"
        reference_api_reference_path = reference_path / PurePosixPath("api-reference")
        api_reference_md_template_mapping = {"title": api_reference_title}
        api_reference_md_template = Template(
            DOCUMENTER_JINJA_ENVIRONMENT,
            TemplateFile(
                Path("api_reference.md"),
                output_directory=DOCUMENTATION_PATH / reference_api_reference_path,
                output_file_name=index_md_file_path,
            ),
            api_reference_md_template_mapping,
        )
        init_directory = directory_with_new_file(
            init_directory, api_reference_md_template
        )
        # <documentation>/tutorials/index.md
        tutorials_title = "Tutorials"
        tutorials_path = PurePosixPath("tutorials")
        tutorials_md_template_mapping = {"title": tutorials_title}
        tutorials_md_template = Template(
            DOCUMENTER_JINJA_ENVIRONMENT,
            TemplateFile(
                Path("tutorials.md"),
                output_directory=DOCUMENTATION_PATH / tutorials_path,
                output_file_name=index_md_file_path,
            ),
            tutorials_md_template_mapping,
        )
        init_directory = directory_with_new_file(init_directory, tutorials_md_template)
        # <documentation>/SUMMARY.md
        summary_md_path = Path("SUMMARY.md")
        summary_md_template_mapping = {
            "nav": (
                (NavItem("Home", str(index_md_file_path)), None),
                (
                    NavItem(tutorials_title, str(tutorials_path / index_md_file_path)),
                    None,
                ),
                (
                    NavItem(
                        how_to_guides_title,
                        str(how_to_guides_path / index_md_file_path),
                    ),
                    None,
                ),
                (
                    NavItem(reference_title, str(reference_path / index_md_file_path)),
                    (NavItem(api_reference_title, f"{reference_api_reference_path}/"),),
                ),
                (
                    NavItem(
                        explanation_title, str(explanation_path / index_md_file_path)
                    ),
                    None,
                ),
            )
        }
        summary_md_template = Template(
            DOCUMENTER_JINJA_ENVIRONMENT,
            TemplateFile(summary_md_path, output_directory=DOCUMENTATION_PATH),
            summary_md_template_mapping,
        )
        init_directory = directory_with_new_file(init_directory, summary_md_template)
        # zensical.toml
        project_name = project_metadata.name
        project_authors_names = ", ".join(
            [author.name for author in project_metadata.authors]
        )
        settings = ZensicalSettings(
            project_name=project_name,
            authors=project_authors_names,
            site_path=SITE_FOLDER,
            docs_path=DOCUMENTATION_FOLDER,
            source_path=SOURCE_CODE_FOLDER,
            nav_file=str(summary_md_path),
            line_length=DOCSTRING_CODE_LINE_LENGTH,
            source_module_path=str(
                SOURCE_CODE_PATH / get_package_name_canonical(project_name)
            ),
            api_title=api_reference_title,
            api_path=str(reference_api_reference_path),
        )
        zensical_toml_path = str(cls._zensical_toml_template_file().output_path)
        zensical_toml = ZensicalToml.build(settings)
        if await source.exists(zensical_toml_path):
            existing_zensical_toml = ZensicalToml.from_string(
                await source.file(zensical_toml_path).contents()
            )
            try:
                existing_zensical_toml.merge(zensical_toml)
            except ValueError as exc:
                msg = f"Cannot merge {zensical_toml_path}: {exc}"
                raise ValueError(msg) from exc
            zensical_toml = existing_zensical_toml
        init_directory = init_directory.with_new_file(
            zensical_toml_path, zensical_toml.to_string()
        )
        return init_directory


@dagger.object_type
class Documenter(SDKClientModule):
    """Python SDK documenter."""

    @staticmethod
    def _initializer_cls() -> type[DocumenterInitializer]:
        """Initializer class.

        Returns:
            The initializer class.
        """
        return DocumenterInitializer

    @final
    @classmethod
    def __document(cls, container: Container) -> Directory:
        """Document pipeline.

        Args:
            container: Project container.

        Returns:
            The directory with the documentation files.
        """
        initializer = cls._initializer_cls()
        zensical_toml_file_name = initializer._zensical_toml_template_file().output_path
        zensical_command = cls._build_uv_run_command(
            ["zensical", "build", f"--config-file={zensical_toml_file_name}"]
        )
        return container.with_exec(zensical_command).directory(SITE_FOLDER)

    @final
    @dagger.function(doc="Build project documentation.")
    async def build(
        self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
    ) -> Directory:
        """Build project documentation.

        Args:
            platform: The container platform.

        Returns:
            A directory with the generated documentation.

        Raises:
            dagger.ExecError: If documentation generation fails.
        """
        source = self.source
        exclude = []
        container = await self._exec_container(source, exclude, platform)
        return self.__document(container)

    @final
    @dagger.function(doc="Serve project documentation.")
    async def serve(
        self,
        *,
        port: PortDaggerType = PORT_DAGGER_DEFAULT,
        platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT,
    ) -> Service:
        """Serve project documentation.

        Args:
            port: Service port.
            platform: The container platform.

        Returns:
            Serves the generated documentation.

        Raises:
            dagger.ExecError: If documentation generation fails.
        """
        source = self.source
        exclude = []
        container = await self._exec_container(source, exclude, platform)
        site = self.__document(container)
        initializer = self._initializer_cls()
        zensical_toml_file_name = initializer._zensical_toml_template_file().output_path
        zensical_command = self._build_uv_run_command(
            [
                "zensical",
                "serve",
                f"--config-file={zensical_toml_file_name}",
                f"--dev-addr=0.0.0.0:{port}",
            ]
        )
        return (
            container.with_directory(SITE_FOLDER, site)
            .with_exposed_port(port)
            .as_service(args=zensical_command)
        )


sdk_module: Final = Documenter
