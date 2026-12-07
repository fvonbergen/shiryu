"""GitHub Actions and workflow builders."""

from dataclasses import asdict, dataclass, field
from enum import Enum, unique
from pathlib import Path, PurePosixPath
from types import FunctionType
from typing import Any, Final, final

from dagger_clients.core import Directory

from ...._package import SDK_PACKAGE_NAME
from ..case import to_kebab_case, to_snake_case
from ..dagger.directory import directory_with_new_file
from ..dagger.metadata import DaggerModuleMetadata
from ..template import Template, TemplateFile
from ..vcs import VCS_PRIMARY_BRANCH
from .common import (
    CHECKOUT_ACTION_VERSION,
    DAGGER_FOR_GITHUB_ACTION_VERSION,
    MATCHING_TAGS_REGEX,
    SDKModuleFunctionParameters,
    build_export_chain,
    get_sdk_module_function_parameters,
)
from .templates import SCM_JINJA_ENVIRONMENT

GITHUB_FOLDER: Final = ".github"


@final
@dataclass(frozen=True, slots=True)
class GitHubActionInput:
    """GitHubActionInput class."""

    name: str
    description: str
    required: str | None
    default: str | None


type GitHubActionInputs = set[GitHubActionInput]


@final
@dataclass(frozen=True, slots=True)
class GitHubAction:
    """GitHubAction class."""

    id: str
    name: str
    template: Template
    function_parameters: SDKModuleFunctionParameters


type GitHubActions = set[GitHubAction]


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowStepEnvParameter:
    """GitHubWorkflowStepEnvParameter class."""

    name: str
    value: str


type GitHubWorkflowStepEnvParameters = tuple[GitHubWorkflowStepEnvParameter, ...]


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowStepInputParameter:
    """GitHubWorkflowStepInputParameter class."""

    name: str
    value: str


type GitHubWorkflowStepInputParameters = tuple[GitHubWorkflowStepInputParameter, ...]


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowRunStep:
    """GitHubWorkflowRunStep class."""

    id: str
    name: str
    uses: str
    env: GitHubWorkflowStepEnvParameters
    with_: GitHubWorkflowStepInputParameters


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowJobStep:
    """GitHubWorkflowJobStep class."""

    id: str
    name: str
    uses: str
    with_: GitHubWorkflowStepInputParameters


type GitHubWorkflowJobSteps = tuple[GitHubWorkflowJobStep, ...]


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowTriggerActionPush:
    """GitHubWorkflowTriggerActionPush class."""

    branches: tuple[str, ...] | None = field(default=None, kw_only=True)
    tags: tuple[str, ...] | None = field(default=None, kw_only=True)


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowTriggerActionWorkflowDispatch:
    """GitHubWorkflowTriggerActionWorkflowDispatch class."""

    inputs: dict[str, str] | None = field(default=None, kw_only=True)


class UnsetType(Enum):
    """Sentinel type to distinguish unprovided fields from explicit `None` values."""

    UNSET = object()


UNSET: Final = UnsetType.UNSET


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowTriggerAction:
    """GitHubWorkflowTriggerAction class."""

    push: GitHubWorkflowTriggerActionPush | UnsetType | None = field(
        default=None, kw_only=True
    )
    workflow_dispatch: (
        GitHubWorkflowTriggerActionWorkflowDispatch | UnsetType | None
    ) = field(default=None, kw_only=True)

    def asdict(self) -> dict[str, Any]:
        """Convert the trigger action to a dictionary, excluding `UNSET` fields."""

        def _drop_unset_factory(data: list[tuple[str, Any]]) -> dict[str, Any]:
            return {k: v for k, v in data if v is not UNSET}

        return asdict(self, dict_factory=_drop_unset_factory)


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowProperties:
    """GitHubWorkflowProperties class."""

    name: str
    on: GitHubWorkflowTriggerAction
    permissions: tuple[tuple[str, str], ...] = field(default=(), kw_only=True)
    concurrency: tuple[str, bool] | None = field(default=None, kw_only=True)


@final
@unique
class GitHubWorkflowId(Enum):
    """GitHubWorkflowId options."""

    DEPLOY = GitHubWorkflowProperties(
        "deploy",
        GitHubWorkflowTriggerAction(
            push=GitHubWorkflowTriggerActionPush(
                branches=(VCS_PRIMARY_BRANCH,), tags=(MATCHING_TAGS_REGEX,)
            ),
            workflow_dispatch=UNSET,
        ),
        permissions=(("contents", "read"),),
        # TODO: This should be modified by the documentation module.
        concurrency=("pages", False),
    )
    PUBLISH = GitHubWorkflowProperties(
        "publish",
        GitHubWorkflowTriggerAction(
            push=GitHubWorkflowTriggerActionPush(tags=(MATCHING_TAGS_REGEX,)),
            workflow_dispatch=UNSET,
        ),
        permissions=(("contents", "read"),),
    )
    QUALITY = GitHubWorkflowProperties(
        "quality",
        GitHubWorkflowTriggerAction(push=None, workflow_dispatch=UNSET),
        permissions=(("contents", "read"),),
    )
    RELEASE = GitHubWorkflowProperties(
        "release",
        GitHubWorkflowTriggerAction(push=UNSET, workflow_dispatch=None),
        permissions=(("contents", "read"),),
    )


@final
@dataclass(frozen=True, slots=True)
class GitHubJobEnvironment:
    """GitHubJobEnvironment class."""

    name: str
    url: str


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowJob:
    """GitHubWorkflowJob class."""

    id: str
    name: str
    steps: GitHubWorkflowJobSteps
    environment: GitHubJobEnvironment | None = field(default=None, kw_only=True)
    needs: tuple[str, ...] = field(default=(), kw_only=True)
    condition: str | None = field(default=None, kw_only=True)
    outputs: tuple[tuple[str, str], ...] = field(default=(), kw_only=True)
    permissions: tuple[tuple[str, str], ...] = field(default=(), kw_only=True)


type GitHubWorkflows = dict[GitHubWorkflowId, set[GitHubWorkflowJob]]


@final
@dataclass(slots=True)
class GitHubActionsWorkflows:
    """GitHubActionsWorkflows class."""

    actions: GitHubActions = field(default_factory=set)
    workflows: GitHubWorkflows = field(
        default_factory=lambda: {stage: set() for stage in GitHubWorkflowId}
    )


def github_init(
    directory: Directory, github_actions_workflows: GitHubActionsWorkflows
) -> Directory:
    """Initialize the directory with GitHub files and folders.

    Args:
        directory: Target directory to populate with generated GitHub files.
        github_actions_workflows: Actions and workflows mapping for rendering templates.

    Returns:
        Updated directory containing the generated GitHub files.

    Raises:
        TemplateError: If rendering a GitHub template or writing a file fails.
    """
    for github_action in github_actions_workflows.actions:
        directory = directory_with_new_file(directory, github_action.template)

    for (
        github_workflow,
        github_workflow_jobs,
    ) in github_actions_workflows.workflows.items():
        github_workflow_name = github_workflow.value.name
        workflow_name = f"{github_workflow_name}.yml"
        github_workflow_yml_template_mapping = {
            "name": github_workflow_name,
            "on": github_workflow.value.on.asdict(),
            "permissions": github_workflow.value.permissions,
            "concurrency": github_workflow.value.concurrency,
            "jobs": github_workflow_jobs,
        }
        github_workflow_yml_template = Template(
            SCM_JINJA_ENVIRONMENT,
            TemplateFile(
                Path("github/workflow.yml"),
                output_directory=PurePosixPath(GITHUB_FOLDER) / "workflows",
                output_file_name=PurePosixPath(workflow_name),
            ),
            github_workflow_yml_template_mapping,
        )
        directory = directory_with_new_file(directory, github_workflow_yml_template)
    return directory


def build_github_action(
    sdk_module_name: str,
    sdk_module_function: FunctionType,
    sdk_dagger_module_metadata: DaggerModuleMetadata,
    *,
    export_path: PurePosixPath | None = None,
) -> GitHubAction:
    """Build a GitHub Action.

    Args:
        sdk_module_name: Target SDK module name.
        sdk_module_function: SDK function invoked by the action.
        sdk_dagger_module_metadata: Metadata with target version and Git ref.
        export_path: Optional output path exported from the Dagger call.

    Returns:
        Constructed GitHub Action with its template and parameters.

    Raises:
        ValueError: If function parameters or export options are invalid.
    """
    sdk_module_name_title = sdk_module_name.title()
    sdk_module_function_name = to_kebab_case(sdk_module_function.__name__)
    id_ = to_snake_case(f"{sdk_module_name_title}{sdk_module_function_name.title()}")
    name = f"{sdk_module_name_title} {sdk_module_function_name}"
    sdk_module_function_parameters = get_sdk_module_function_parameters(
        sdk_module_function
    )
    export_chain = build_export_chain(sdk_module_name, sdk_module_function, export_path)

    formatted_parameters = [
        (
            f"{parameter.option}="
            f"""{
                f"env://{parameter.name.upper()}"
                if parameter.is_secret
                else f'"${{{{ inputs.{parameter.name} }}}}"'
            }"""
        )
        for parameter in sdk_module_function_parameters
    ]
    sdk_git_ref_name_input_name = "sdk_git_ref_name"
    github_action_inputs: GitHubActionInputs = {
        GitHubActionInput("dagger_cloud_token", "Dagger cloud token", None, None),
        GitHubActionInput(
            sdk_git_ref_name_input_name,
            f"{SDK_PACKAGE_NAME} git ref name",
            "false",
            sdk_dagger_module_metadata.git_ref_name,
        ),
    }
    for parameter in sdk_module_function_parameters:
        github_action_inputs.add(
            GitHubActionInput(
                parameter.name, parameter.description, None, parameter.default
            )
        )

    action_yml_template_mapping = {
        "function": sdk_module_function_name,
        "module": sdk_module_name,
        "inputs": github_action_inputs,
        "steps": (
            GitHubWorkflowRunStep(
                f"call_dagger_{id_}",
                f"Call Dagger {name}",
                f"dagger/dagger-for-github@v{DAGGER_FOR_GITHUB_ACTION_VERSION}",
                tuple(
                    GitHubWorkflowStepEnvParameter(
                        parameter.name.upper(), f'"${{{{ inputs.{parameter.name} }}}}"'
                    )
                    for parameter in sdk_module_function_parameters
                    if parameter.is_secret
                ),
                (
                    GitHubWorkflowStepInputParameter(
                        "version", f'"{sdk_dagger_module_metadata.target_version}"'
                    ),
                    GitHubWorkflowStepInputParameter("verb", "call"),
                    GitHubWorkflowStepInputParameter(
                        "module",
                        f"github.com/fvonbergen/{SDK_PACKAGE_NAME}@"
                        f"${{{{ inputs.{sdk_git_ref_name_input_name} }}}}",
                    ),
                    GitHubWorkflowStepInputParameter(
                        "args",
                        " ".join(
                            [
                                f"{sdk_module_name} {sdk_module_function_name}",
                                *formatted_parameters,
                                *export_chain,
                            ]
                        ),
                    ),
                    GitHubWorkflowStepInputParameter(
                        "cloud-token", "${{ inputs.dagger_cloud_token }}"
                    ),
                ),
            ),
        ),
    }
    action_yml_template = Template(
        SCM_JINJA_ENVIRONMENT,
        TemplateFile(
            Path("github/action.yml"),
            output_directory=PurePosixPath(GITHUB_FOLDER) / "actions" / id_,
        ),
        action_yml_template_mapping,
    )
    return GitHubAction(id_, name, action_yml_template, sdk_module_function_parameters)


def build_github_workflow_checkout_job(
    with_: GitHubWorkflowStepInputParameters = (),
) -> GitHubWorkflowJobStep:
    """Build a GitHub Actions workflow job step for checking out code.

    Args:
        with_: Optional input parameters passed to the checkout action.

    Returns:
        Configured checkout workflow job step.

    Raises:
        ValueError: If checkout input parameters are invalid.
    """
    return GitHubWorkflowJobStep(
        "check_out_code",
        "Check out code",
        f"actions/checkout@v{CHECKOUT_ACTION_VERSION}",
        with_,
    )


def build_github_workflow_job(  # noqa: PLR0913
    github_action: GitHubAction,
    sdk_dagger_module_git_ref_name: str,
    pre_steps: GitHubWorkflowJobSteps,
    *,
    job_environment: GitHubJobEnvironment | None = None,
    post_steps: GitHubWorkflowJobSteps = (),
    needs: tuple[str, ...] = (),
    condition: str | None = None,
    outputs: tuple[tuple[str, str], ...] = (),
    permissions: tuple[tuple[str, str], ...] = (),
) -> GitHubWorkflowJob:
    """Build a GitHub workflow job.

    Args:
        github_action: GitHub Action invoked within the job.
        sdk_dagger_module_git_ref_name: Git ref name passed to the action's SDK input.
        pre_steps: Steps executed before the action step.
        job_environment: Optional GitHub deployment environment configuration.
        post_steps: Steps executed after the action step.
        needs: Upstream job IDs required before this job runs.
        condition: Optional job `if` condition expression.
        outputs: Optional job output key-value pairs.
        permissions: Optional job permission scope pairs.

    Returns:
        Constructed GitHub workflow job.

    Raises:
        AttributeError: If action or template path attributes are missing.
    """
    action_step_input_parameters = tuple(
        GitHubWorkflowStepInputParameter(parameter.name, f'"{parameter.default}"')
        if parameter.default is not None
        else GitHubWorkflowStepInputParameter(
            parameter.name, f"${{{{ secrets.{parameter.name.upper()} }}}}"
        )
        for parameter in github_action.function_parameters
    )
    id_ = github_action.id
    name = github_action.name
    action_step = GitHubWorkflowJobStep(
        id_,
        name,
        f'"./{github_action.template.template_file.output_path.parent}"',
        (
            GitHubWorkflowStepInputParameter(
                "dagger_cloud_token", "${{ secrets.DAGGER_CLOUD_TOKEN }}"
            ),
            GitHubWorkflowStepInputParameter(
                "sdk_git_ref_name", f'"{sdk_dagger_module_git_ref_name}"'
            ),
            *action_step_input_parameters,
        ),
    )
    return GitHubWorkflowJob(
        id_,
        name,
        (*pre_steps, action_step, *post_steps),
        environment=job_environment,
        needs=needs,
        condition=condition,
        outputs=outputs,
        permissions=permissions,
    )
