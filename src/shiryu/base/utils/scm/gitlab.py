"""GitLab CI jobs and stages builders."""

from dataclasses import dataclass, field
from enum import Enum, StrEnum, unique
from pathlib import Path, PurePosixPath
from types import FunctionType
from typing import Final, final

from dagger_clients.core import Directory

from ...._package import SDK_PACKAGE_NAME
from ..case import to_kebab_case, to_snake_case
from ..dagger.directory import directory_with_new_file
from ..template import Template, TemplateFile
from ..vcs import VCS_PRIMARY_BRANCH
from .common import (
    MATCHING_TAGS_REGEX,
    SDKModuleFunctionParameter,
    SDKModuleFunctionParameters,
    build_export_chain,
    get_sdk_module_function_parameters,
)
from .templates import SCM_JINJA_ENVIRONMENT

GITLAB_FOLDER: Final = ".gitlab"
GITLAB_JOBS_FOLDER: Final = "jobs"

type GitLabArrayElementType = str
type GitLabArrayType = tuple[GitLabArrayElementType, ...]
type GitLabScript = GitLabArrayType


@final
@dataclass(frozen=True, slots=True)
class GitLabArtifacts:
    """GitLabArtifacts class."""

    paths: GitLabArrayType


@final
@dataclass(frozen=True, slots=True)
class GitLabVariable:
    """GitLabVariable class."""

    name: str
    value: str


type GitLabVariables = tuple[GitLabVariable, ...]
type GitLabStageRules = GitLabArrayType
type GitLabStageName = str


# https://docs.gitlab.com/ci/yaml/#when
@final
@unique
class GitLabJobWhen(StrEnum):
    """GitLabJobWhen options."""

    ON_SUCCESS = "on_success"
    ON_FAILURE = "on_failure"
    NEVER = "never"
    ALWAYS = "always"
    MANUAL = "manual"
    DELAYED = "delayed"


# https://docs.gitlab.com/ci/yaml/#environmentdeployment_tier
@final
@unique
class GitLabJobEnvironmentDeploymentTier(StrEnum):
    """GitLabJobEnvironmentDeploymentTier options."""

    DEVELOPMENT = "development"
    OTHER = "other"
    PRODUCTION = "production"
    STAGING = "staging"
    TESTING = "testing"


@final
@dataclass(frozen=True, slots=True)
class GitLabJobEnvironment:
    """GitLabJobEnvironment class."""

    name: str
    deployment_tier: GitLabJobEnvironmentDeploymentTier


@final
@unique
class GitLabJobEnvironmentId(Enum):
    """GitLabJobEnvironmentId options."""

    DEVELOPMENT = GitLabJobEnvironment(
        GitLabJobEnvironmentDeploymentTier.DEVELOPMENT.value,
        GitLabJobEnvironmentDeploymentTier.DEVELOPMENT,
    )
    PRODUCTION = GitLabJobEnvironment(
        GitLabJobEnvironmentDeploymentTier.PRODUCTION.value,
        GitLabJobEnvironmentDeploymentTier.PRODUCTION,
    )
    STAGING = GitLabJobEnvironment(
        GitLabJobEnvironmentDeploymentTier.STAGING.value,
        GitLabJobEnvironmentDeploymentTier.STAGING,
    )
    TESTING = GitLabJobEnvironment(
        GitLabJobEnvironmentDeploymentTier.TESTING.value,
        GitLabJobEnvironmentDeploymentTier.TESTING,
    )


@final
@dataclass(frozen=True, slots=True)
class GitLabStageJob:
    """GitLabStageJob class."""

    name: str
    stage: GitLabStageName
    needs: GitLabArrayType
    rules: GitLabStageRules
    path: str | None = field(default=None, kw_only=True)
    extends: GitLabArrayType = field(default=(), kw_only=True)
    variables: GitLabVariables = field(default=(), kw_only=True)
    when: GitLabJobWhen | None = field(default=None, kw_only=True)
    script: GitLabScript = field(default=(), kw_only=True)
    environment: GitLabJobEnvironment | None = field(default=None, kw_only=True)
    artifacts: GitLabArtifacts | None = field(default=None, kw_only=True)


@final
@dataclass(frozen=True, slots=True)
class GitLabStageProperties:
    """GitLabStageProperties class."""

    name: GitLabStageName
    rules: GitLabStageRules


@final
@unique
class GitLabStageId(Enum):
    """GitLabStageId options."""

    DEPLOY = GitLabStageProperties(
        "deploy",
        (
            f'$CI_COMMIT_BRANCH == "{VCS_PRIMARY_BRANCH}"',
            f"$CI_COMMIT_TAG =~ /^{MATCHING_TAGS_REGEX}$/",
        ),
    )
    PUBLISH = GitLabStageProperties(
        "publish",
        (f"$CI_COMMIT_TAG =~ /^{MATCHING_TAGS_REGEX}$/",),
    )
    QUALITY = GitLabStageProperties("quality", ())
    RELEASE = GitLabStageProperties(
        "release",
        (
            f'$CI_COMMIT_BRANCH == "{VCS_PRIMARY_BRANCH}" && '
            f"$CI_COMMIT_TAG !~ /^{MATCHING_TAGS_REGEX}$/ && "
            "$CI_COMMIT_MESSAGE !~ /^bump: version/",
        ),
    )


@final
@dataclass(frozen=True, slots=True)
class GitLabJob:
    """GitLabJob class."""

    id_: str
    name: str
    template: Template
    function_parameters: SDKModuleFunctionParameters


type GitLabJobs = set[GitLabJob]
type GitLabStages = dict[GitLabStageId, set[GitLabStageJob]]


@final
@dataclass(slots=True)
class GitLabJobsStages:
    """GitLabJobsStages class."""

    jobs: GitLabJobs = field(default_factory=set)
    stages: GitLabStages = field(
        default_factory=lambda: {stage: set() for stage in GitLabStageId}
    )


def gitlab_init(
    directory: Directory, gitlab_jobs_stages: GitLabJobsStages
) -> Directory:
    """Initialize the directory with GitLab files and folders.

    Args:
        directory: Target directory to populate with generated GitLab files.
        gitlab_jobs_stages: Jobs and stage mappings used to render templates.

    Returns:
        Updated directory containing the generated GitLab files.

    Raises:
        TemplateError: If rendering a GitLab template or writing a file fails.
    """
    for gitlab_job in gitlab_jobs_stages.jobs:
        directory = directory_with_new_file(directory, gitlab_job.template)

    gitlab_ci_stages: dict[str, str] = {}
    gitlab_stage_jobs_by_id = dict(gitlab_jobs_stages.stages.items())
    for gitlab_stage in GitLabStageId:
        gitlab_stage_jobs = gitlab_stage_jobs_by_id.get(gitlab_stage)
        if gitlab_stage_jobs is None:
            continue
        gitlab_stage_name = gitlab_stage.value.name
        gitlab_stage_file_name = f"{gitlab_stage_name}.yml"
        gitlab_stage_yml_template_mapping = {"jobs": gitlab_stage_jobs}
        gitlab_stage_yml_template = Template(
            SCM_JINJA_ENVIRONMENT,
            TemplateFile(
                Path("gitlab/stage.yml"),
                output_directory=PurePosixPath(GITLAB_FOLDER) / "stages",
                output_file_name=PurePosixPath(gitlab_stage_file_name),
            ),
            gitlab_stage_yml_template_mapping,
        )
        gitlab_ci_stages[gitlab_stage_name] = str(
            gitlab_stage_yml_template.template_file.output_path
        )
        directory = directory_with_new_file(directory, gitlab_stage_yml_template)

    gitlab_ci_yml_template_mapping = {
        "stages": [stage_name.lower() for stage_name in gitlab_ci_stages],
        "paths": gitlab_ci_stages.values(),
    }
    gitlab_ci_yml_template = Template(
        SCM_JINJA_ENVIRONMENT,
        TemplateFile(Path("gitlab/.gitlab-ci.yml")),
        gitlab_ci_yml_template_mapping,
    )
    directory = directory_with_new_file(directory, gitlab_ci_yml_template)
    return directory


def _gitlab_param_manage(
    param: SDKModuleFunctionParameter,
) -> tuple[GitLabVariable, str]:
    """Map a parameter to a GitLab variable and shell option string.

    Args:
        param: SDK function parameter metadata.

    Returns:
        Tuple of the GitLab variable and formatted shell CLI option.

    Raises:
        ValueError: If parameter attributes cannot form a valid variable or option.
    """
    env_name = param.name.upper()
    if param.is_secret:
        var_name, value = f"{env_name}_", f"env://{env_name}"
    elif param.default is not None:
        var_name, value = env_name, str(param.default)
    else:
        var_name, value = env_name, f"${{{env_name}}}"
    return GitLabVariable(var_name, value), f'{param.option}="${{{var_name}}}"'


def build_gitlab_job(  # noqa: PLR0913
    sdk_module_name: str,
    sdk_module_function: FunctionType,
    sdk_dagger_module_git_ref_name: str,
    *,
    variables: GitLabVariables = (),
    pre_script: GitLabScript = (),
    export_path: PurePosixPath | None = None,
    post_script: GitLabScript = (),
    artifacts: GitLabArtifacts | None = None,
) -> GitLabJob:
    """Build a GitLab job.

    Args:
        sdk_module_name: Target SDK module name.
        sdk_module_function: SDK function invoked by the job.
        sdk_dagger_module_git_ref_name: Git ref used to load the Dagger module.
        variables: Extra GitLab CI variables for the job.
        pre_script: Commands run before the Dagger call.
        export_path: Optional output path exported from the Dagger call.
        post_script: Commands run after the Dagger call.
        artifacts: Optional GitLab artifact configuration.

    Returns:
        Constructed GitLab job with its template and parameters.

    Raises:
        ValueError: If function parameters or export options are invalid.
    """
    sdk_module_function_name = to_kebab_case(sdk_module_function.__name__)
    sdk_module_name_title = sdk_module_name.title()
    id_ = f"{sdk_module_name_title} {sdk_module_function_name}"
    sdk_module_function_parameters = get_sdk_module_function_parameters(
        sdk_module_function
    )
    export_chain = build_export_chain(sdk_module_name, sdk_module_function, export_path)
    job_name = f".{
        to_snake_case(f'{sdk_module_name_title}{sdk_module_function_name.title()}')
    }"
    sdk_git_ref_name_gitlab_variable = GitLabVariable(
        "SDK_GIT_REF_NAME", sdk_dagger_module_git_ref_name
    )

    if sdk_module_function_parameters:
        param_variables, formatted_parameters = zip(
            *map(_gitlab_param_manage, sdk_module_function_parameters), strict=True
        )
    else:
        param_variables, formatted_parameters = (), ()

    job_variables = (sdk_git_ref_name_gitlab_variable, *variables, *param_variables)

    # TODO: we can look for best ways to know where the url of the module is located
    sdk_module_gitlab_url = f"gitlab.com/fvonbergen1/{SDK_PACKAGE_NAME}"
    dagger_call_script = " ".join(
        [
            (
                "dagger "
                f"--load-module={sdk_module_gitlab_url}@${{{sdk_git_ref_name_gitlab_variable.name}}}"
                f" api call {sdk_module_name} {sdk_module_function_name}"
            ),
            *formatted_parameters,
            *export_chain,
        ],
    )
    job_yml_template_mapping = {
        "name": job_name,
        "variables": job_variables,
        "scripts": (*pre_script, dagger_call_script, *post_script),
        "artifacts": artifacts,
    }
    job_yml_template = Template(
        SCM_JINJA_ENVIRONMENT,
        TemplateFile(
            Path("gitlab/job.yml"),
            output_directory=PurePosixPath(GITLAB_FOLDER) / GITLAB_JOBS_FOLDER,
            output_file_name=PurePosixPath(f"{job_name}.yml"),
        ),
        job_yml_template_mapping,
    )
    return GitLabJob(id_, job_name, job_yml_template, sdk_module_function_parameters)


def build_gitlab_stage_name(
    gitlab_stage_id: GitLabStageId, gitlab_job: GitLabJob
) -> str:
    """Build a GitLab stage name from a stage ID and a job object.

    Args:
        gitlab_stage_id: Target GitLab stage identifier.
        gitlab_job: Associated GitLab job definition.

    Returns:
        Combined stage and job name string.

    Raises:
        AttributeError: If the stage ID or job lacks expected attributes.
    """
    return f"{gitlab_stage_id.name.lower()} {gitlab_job.id_}"


def build_gitlab_stage_job(
    gitlab_stage_id: GitLabStageId,
    gitlab_job: GitLabJob,
    *,
    needs: GitLabArrayType = (),
    when: GitLabJobWhen | None = None,
    environment: GitLabJobEnvironment | None = None,
) -> GitLabStageJob:
    """Build a GitLab stage job.

    Args:
        gitlab_stage_id: Target GitLab stage identifier.
        gitlab_job: Base GitLab job extended by the stage job.
        needs: Upstream jobs required before this job runs.
        when: Optional GitLab job execution condition.
        environment: Optional GitLab deployment environment configuration.

    Returns:
        Configured GitLab stage job.

    Raises:
        AttributeError: If stage or job template attributes are missing.
    """
    return GitLabStageJob(
        build_gitlab_stage_name(gitlab_stage_id, gitlab_job),
        gitlab_stage_id.name.lower(),
        needs,
        gitlab_stage_id.value.rules,
        path=str(gitlab_job.template.template_file.output_path),
        extends=(gitlab_job.name,),
        variables=(),
        when=when,
        environment=environment,
    )
