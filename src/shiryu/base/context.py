"""context module."""

from dataclasses import dataclass, field
from typing import final

from .utils.scm.github import GitHubActionsWorkflows
from .utils.scm.gitlab import GitLabJobsStages
from .utils.template.renderer import Template

type VCSExcludeFilesAndFolders = set[str]


@final
@dataclass(slots=True)
class SDKModuleInitContextDirectoryVcs:
    """Version Control System (VCS) initialization context directory.

    Attributes:
        exclude_files_folders: A set of file patterns or paths to ignore.
    """

    exclude_files_folders: VCSExcludeFilesAndFolders = field(default_factory=set)


@final
@dataclass(slots=True)
class SDKModuleInitContextDirectoryScm:
    """Source Control Management (SCM) initialization context directory.

    Attributes:
        github_actions_workflows: Context data tracking GitHub actions and workflows.
        gitlab_jobs_stages: Context data tracking GitLab jobs and pipeline stages.
    """

    github_actions_workflows: GitHubActionsWorkflows = field(
        default_factory=GitHubActionsWorkflows
    )
    gitlab_jobs_stages: GitLabJobsStages = field(default_factory=GitLabJobsStages)


@final
class Templates(dict[str, Template]):
    """Templates of the files to generate, keyed by output path."""

    def __setitem__(self, key: str, value: Template) -> None:
        """Set a key without overwriting an existing entry.

        Args:
            key: Output path.
            value: Template generating it.

        Raises:
            KeyError: If `key` already exists in the mapping.
        """
        if key in self:
            msg = f"Key already exists and cannot be overwritten: {key!r}"
            raise KeyError(msg)

        super().__setitem__(key, value)

    def add(self, template: Template) -> None:
        """Add a template under its output path.

        Args:
            template: Template of a file to generate.
        """
        self[str(template.template_file.output_path)] = template


type Folders = set[str]


@dataclass(slots=True)
class SDKModuleInitContextDirectory:
    """Composite initialization context directory.

    Attributes:
        vcs: Version control system initialization context directory.
        scm: Source control management initialization context directory.
        templates: Templates of the files to generate, keyed by output path.
        folders: Empty folders to generate.
    """

    vcs: SDKModuleInitContextDirectoryVcs = field(
        default_factory=SDKModuleInitContextDirectoryVcs
    )
    scm: SDKModuleInitContextDirectoryScm = field(
        default_factory=SDKModuleInitContextDirectoryScm
    )
    templates: Templates = field(default_factory=Templates)
    folders: Folders = field(default_factory=set)


@dataclass(slots=True)
class SDKModuleInitContextContainer:
    """Configuration context applied when bootstrapping systemic execution containers.

    Attributes:
        container_packages: A frozen set of container package dependencies to inject.
    """

    container_packages: set[str] = field(default_factory=set)
