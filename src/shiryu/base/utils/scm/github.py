"""GitHub Actions and workflow builders."""

from dataclasses import asdict, dataclass, field
from enum import Enum, unique
from pathlib import Path, PurePosixPath
from types import FunctionType
from typing import Any, Final, final

from packaging.version import Version

from ...._package import SDK_PACKAGE_NAME
from ..case import to_kebab_case, to_snake_case
from ..dagger.metadata import DaggerTargetVersion
from ..template import Template, TemplateFile
from ..vcs import VCS_PRIMARY_BRANCH
from .common import (
    MATCHING_TAGS_REGEX,
    SDKModuleFunctionParameters,
    build_export_chain,
    get_sdk_module_function_parameters,
)
from .templates import SCM_JINJA_ENVIRONMENT

# PINNED: dagger-for-github action version (2026/11/22)
DAGGER_FOR_GITHUB_ACTION_SHA: Final = "27b130bf0f79a7f6fbbbe0fbca6760dc9bb40a77"
DAGGER_FOR_GITHUB_ACTION_VERSION: Final = Version("8.4.1")
DAGGER_FOR_GITHUB_ACTION: Final = (
    f"dagger/dagger-for-github@{DAGGER_FOR_GITHUB_ACTION_SHA} "
    f"# v{DAGGER_FOR_GITHUB_ACTION_VERSION}"
)
# PINNED: checkout action version (2026/11/22)
CHECKOUT_ACTION_SHA: Final = "3d3c42e5aac5ba805825da76410c181273ba90b1"
CHECKOUT_ACTION_VERSION: Final = Version("7.0.1")
CHECKOUT_ACTION: Final = (
    f"actions/checkout@{CHECKOUT_ACTION_SHA} # v{CHECKOUT_ACTION_VERSION}"
)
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


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowTriggerActionPullRequest:
    """GitHubWorkflowTriggerActionPullRequest class."""


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowTriggerAction:
    """GitHubWorkflowTriggerAction class."""

    pull_request: GitHubWorkflowTriggerActionPullRequest | None = field(
        default=None, kw_only=True
    )
    push: GitHubWorkflowTriggerActionPush | None = field(default=None, kw_only=True)
    workflow_dispatch: GitHubWorkflowTriggerActionWorkflowDispatch | None = field(
        default=None, kw_only=True
    )

    def asdict(self) -> dict[str, Any]:
        """Convert the trigger action to a dictionary, excluding unset triggers."""
        return {k: v for k, v in asdict(self).items() if v is not None}


# https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#concurrency
@final
@dataclass(frozen=True, slots=True)
class GitHubConcurrency:
    """GitHubConcurrency class."""

    group: str
    cancel_in_progress: bool = field(default=False, kw_only=True)


@final
@dataclass(frozen=True, slots=True)
class GitHubWorkflowProperties:
    """GitHubWorkflowProperties class."""

    name: str
    on: GitHubWorkflowTriggerAction
    permissions: tuple[tuple[str, str], ...] = field(default=(), kw_only=True)
    concurrency: GitHubConcurrency | None = field(default=None, kw_only=True)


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
        ),
        permissions=(("contents", "read"),),
    )
    PUBLISH = GitHubWorkflowProperties(
        "publish",
        GitHubWorkflowTriggerAction(
            push=GitHubWorkflowTriggerActionPush(tags=(MATCHING_TAGS_REGEX,))
        ),
        permissions=(("contents", "read"),),
    )
    QUALITY = GitHubWorkflowProperties(
        "quality",
        GitHubWorkflowTriggerAction(
            pull_request=GitHubWorkflowTriggerActionPullRequest(),
            push=GitHubWorkflowTriggerActionPush(branches=(VCS_PRIMARY_BRANCH,)),
        ),
        permissions=(("contents", "read"),),
        # A new push cancels the outdated run of a pull request, never one of a branch.
        concurrency=GitHubConcurrency(
            "${{ github.workflow }}-${{ github.head_ref || github.run_id }}",
            cancel_in_progress=True,
        ),
    )
    RELEASE = GitHubWorkflowProperties(
        "release",
        GitHubWorkflowTriggerAction(
            workflow_dispatch=GitHubWorkflowTriggerActionWorkflowDispatch()
        ),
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
    permissions: tuple[tuple[str, str], ...] = field(default=(), kw_only=True)
    concurrency: GitHubConcurrency | None = field(default=None, kw_only=True)


type GitHubWorkflows = dict[GitHubWorkflowId, set[GitHubWorkflowJob]]


@final
@dataclass(slots=True)
class GitHubActionsWorkflows:
    """GitHubActionsWorkflows class."""

    actions: GitHubActions = field(default_factory=set)
    workflows: GitHubWorkflows = field(
        default_factory=lambda: {stage: set() for stage in GitHubWorkflowId}
    )


def github_templates(
    github_actions_workflows: GitHubActionsWorkflows,
) -> list[Template]:
    """Templates of the GitHub files.

    Args:
        github_actions_workflows: Actions and workflows mapping for rendering templates.

    Returns:
        The templates of the GitHub files.
    """
    templates = [action.template for action in github_actions_workflows.actions]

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
        templates.append(github_workflow_yml_template)
    return templates


def build_github_action(
    sdk_module_name: str,
    sdk_module_function: FunctionType,
    dagger_target_version: DaggerTargetVersion,
    *,
    export_path: PurePosixPath | None = None,
) -> GitHubAction:
    """Build a GitHub Action.

    Args:
        sdk_module_name: Target SDK module name.
        sdk_module_function: SDK function invoked by the action.
        dagger_target_version: Dagger target version.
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
    github_action_inputs: GitHubActionInputs = {
        GitHubActionInput("dagger_cloud_token", "Dagger cloud token", None, None)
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
                DAGGER_FOR_GITHUB_ACTION,
                tuple(
                    GitHubWorkflowStepEnvParameter(
                        parameter.name.upper(), f'"${{{{ inputs.{parameter.name} }}}}"'
                    )
                    for parameter in sdk_module_function_parameters
                    if parameter.is_secret
                ),
                (
                    GitHubWorkflowStepInputParameter(
                        "version", f'"{dagger_target_version}"'
                    ),
                    GitHubWorkflowStepInputParameter("verb", "call"),
                    GitHubWorkflowStepInputParameter(
                        "args",
                        " ".join(
                            [
                                SDK_PACKAGE_NAME,
                                sdk_module_name,
                                sdk_module_function_name,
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
        "check_out_code", "Check out code", CHECKOUT_ACTION, with_
    )


def build_github_workflow_job(  # noqa: PLR0913
    github_action: GitHubAction,
    pre_steps: GitHubWorkflowJobSteps,
    *,
    job_environment: GitHubJobEnvironment | None = None,
    post_steps: GitHubWorkflowJobSteps = (),
    permissions: tuple[tuple[str, str], ...] = (),
    concurrency: GitHubConcurrency | None = None,
) -> GitHubWorkflowJob:
    """Build a GitHub workflow job.

    Args:
        github_action: GitHub Action invoked within the job.
        pre_steps: Steps executed before the action step.
        job_environment: Optional GitHub deployment environment configuration.
        post_steps: Steps executed after the action step.
        permissions: Optional job permission scope pairs.
        concurrency: Optional job concurrency group and whether a new run cancels the
            one in progress.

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
            *action_step_input_parameters,
        ),
    )
    return GitHubWorkflowJob(
        id_,
        name,
        (*pre_steps, action_step, *post_steps),
        environment=job_environment,
        permissions=permissions,
        concurrency=concurrency,
    )
