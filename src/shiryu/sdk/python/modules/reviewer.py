import dagger
import json

from typing import Final, Annotated, final, Dict
from pathlib import Path, PurePosixPath
from dagger_clients.core import core, LLM, Container

from ..module import PythonModule, PythonModuleInitializer, PythonModuleInitContextDirectory
from ..module import DaggerModuleMetadata, ProjectMetadata
from ....utils.template import Mapping, Template, TemplateFile
from ...common.utils import PROJECT_SOURCE_CODE_FOLDER
from ..templates import PYTHON_JINJA_ENVIRONMENT
from ..utils import SystemPrompts
from ...common.module import (
    PLATFORM_DAGGER_DEFAULT,
    PlatformDaggerType,
)


PROJECT_SITE_FOLDER: Final = "site"
PROJECT_SITE_PATH: Final = PurePosixPath(PROJECT_SITE_FOLDER)

LMModelType = str
LLMModelDaggerType = Annotated[LMModelType, dagger.Doc("LLM model used by the audit")]
LLM_MODEL_DAGGER_DEFAULT: Final = "gpt-4.1"

LLMProviderType = str
LLMProviderDaggerType = Annotated[
    LLMProviderType,
    dagger.Doc('LLM provider used by the audit, e.g. "github-copilot", "google" or "anthropic"'),
]
LLM_PROVIDER_DAGGER_DEFAULT: Final = "github-copilot"

TargetBranchType = str
TargetBranchDaggerType = Annotated[
    TargetBranchType,
    dagger.Doc(
        "Git ref to compare against (e.g. origin/main); only the Python files changed since "
        "then are audited. Empty, audits every Python file"
    ),
]
# TODO: change it to main or the default branch of the repository we decide
TARGET_BRANCH_DAGGER_DEFAULT: Final = "feat/add-python-sdk"

LastCommitType = bool
LastCommitDaggerType = Annotated[
    LastCommitType,
    dagger.Doc("Whether to only consider the last commit"),
]
LAST_COMMIT_DAGGER_DEFAULT: Final = True

LimitCommitType = int
LimitCommitDaggerType = Annotated[
    LimitCommitType,
    dagger.Doc("Limit the number of commits to consider"),
]
LIMIT_COMMIT_DAGGER_DEFAULT: Final = 10


_SYSTEM_PROMPT_TEMPLATE_MAPPING: Final = {
    SystemPrompts.DOCUMENT_AUDITOR: "documenter_audit_system_prompt.txt",
    SystemPrompts.DOCUMENT_AUDITOR_AGENT: "documenter_audit_agent_system_prompt.txt",
    SystemPrompts.COMMIT_AUDITOR: "commit_audit_system_prompt.txt",
    SystemPrompts.COMMIT_AUDITOR_AGENT: "commit_audit_agent_system_prompt.txt",
}

SYSTEM_PROMPT_TEMPLATES: Final[dict[SystemPrompts, Template]] = {
    prompt: Template(
        PYTHON_JINJA_ENVIRONMENT,
        TemplateFile(Path(file_name)),
        {"project_src_path": PROJECT_SOURCE_CODE_FOLDER},
    )
    for prompt, file_name in _SYSTEM_PROMPT_TEMPLATE_MAPPING.items()
}

class ReviewerInitializer(PythonModuleInitializer):
    """ReviewerInitializer class."""

    @classmethod
    def _init_context_directory(
        cls,
        init_context_directory: PythonModuleInitContextDirectory,
        shiryu_metadata: DaggerModuleMetadata,
        project_metadata: ProjectMetadata,
    ) -> PythonModuleInitContextDirectory:
        """Initialization directory context used in the SDK module directory initialization.

        Args:
            init_context_directory: SDK module initialization directory context.
            shiryu_metadata: Shiryu metadata.
            project_metadata: Project metadata.

        Returns:
            The updated SDK module initialization directory context.
        """
        init_context_directory = super()._init_context_directory(
            init_context_directory, shiryu_metadata, project_metadata
        )
        # dagger_version = shiryu_metadata.dagger_version
        # shiryu_version = shiryu_metadata.git_tag_or_branch
        sdk_module_cls = Reviewer
        # sdk_language = sdk_module_cls._sdk_name()
        # sdk_module_name = sdk_module_cls.name()
        # sdk_module_function = sdk_module_cls.document
        

        return init_context_directory.evolve(
            vcs=init_context_directory.vcs.evolve(
                exclude_files_folders=init_context_directory.vcs.exclude_files_folders
                | {f"/{PROJECT_SITE_PATH}/"}
            ),
        )


@dagger.object_type
class Reviewer(PythonModule):
    """Python SDK reviewer."""

    @staticmethod
    def _initializer_cls() -> type[ReviewerInitializer]:
        """Initializer class.

        Returns:
            The initializer class.
        """
        return ReviewerInitializer
    
    @final
    @staticmethod
    def _get_system_prompt(system_prompt: SystemPrompts) -> str:
        """Get the system prompt for the LLM.
        
        The fixed instructions go in the system prompt (a cachable prefix prompt)
        and only the source code dump goes in the user prompt.

        Args:
            system_prompt: The system prompt to render.

        Returns:
            The system prompt string.
        """
        return SYSTEM_PROMPT_TEMPLATES[system_prompt].contents

    @final
    async def list_changed_files(
        self,
        *,
        workspace: Container | None = None,
        target_branch: TargetBranchDaggerType = TARGET_BRANCH_DAGGER_DEFAULT
    ) -> list[str]:
        """List the Python source files changed since `target_branch`.

        Includes files modified since merge base with `target_branch` and
        untracked files in the source code folder

        Args:
            target_branch: Git ref to compare against (e.g. main).
            workspace: The container workspace.

        Returns:
            List of changed Python source files.
        """
        # all of src/ or only the ones changed since `changed_since`.
        files = [f"{PROJECT_SOURCE_CODE_FOLDER}/"]
        if target_branch:
            # TODO we can get only those methods that have changed instead of the whole file
            #  to save LLM tokens.
            changed = await workspace.with_exec(
                [  #  Get only the Python files changed since `changed_since`
                    "sh",
                    "-c",
                    'base=$(git merge-base "$1" HEAD) && '
                    'git diff --name-only --diff-filter=d "$base" -- "$2" && '
                    'git ls-files --others --exclude-standard -- "$2"',
                    "sh",
                    target_branch,
                    f"{PROJECT_SOURCE_CODE_FOLDER}/*.py",  # src/*.py
                ]
            ).stdout()
            files = sorted(set(changed.splitlines()))
            if not files:
                return []
        return files

    @final
    async def read_sources(
        self,
        workspace: Container | None=None,
        *,
        files: list[str]
    ) -> str:
        """
        Read the contents of the specified Python source files with line numbers.

        Args:
            files: List of Python source files to read.

        Returns:
            Concatenated string of file contents with line numbers.
        """
        return await workspace.with_exec(
            [  # Find all Python files and dump their contents with line numbers for LLM audit
                "sh",
                "-c",
                'find "$@" -name "*.py" -exec echo "=== FILE: {} ===" \\; '
                "-exec awk '{printf \"%d %s\\n\", FNR, $0}' {} \\;",
                "sh",
                *files,
            ]
        ).stdout()

    @final
    @dagger.function(doc="Audit source code docstrings.")
    async def document_audit(
        self,
        *,
        model: LLMModelDaggerType = LLM_MODEL_DAGGER_DEFAULT,
        provider: LLMProviderDaggerType = LLM_PROVIDER_DAGGER_DEFAULT,
        target_branch: TargetBranchDaggerType = TARGET_BRANCH_DAGGER_DEFAULT,
        platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT,
    ) -> str:
        """Run LLM audit on source code docstrings.

        Args:
            model: The LLM model.
            provider: The LLM provider.
            target_branch: Git ref to compare against (e.g. main); only
              the Python files changed since then are audited. Empty audits every Python file.
            platform: The container platform.

        Returns:
            Audit report string.
        """
        exclude = []
        workspace = await self._exec_container(self.source, exclude, platform)

        if not (files:=await self.list_changed_files(
            workspace=workspace, target_branch=target_branch)
            ):
            return json.dumps(
                {
                    "summary": {"total_files": 0, "total_issues": 0, "health_score": 100},
                    "issues": [],
                }
            )

        # Extract source code context before calling LLM
        source_code_dump = await self.read_sources(workspace, files=files)
       
        documenter_audit_propmpt_txt_template_mapping: Mapping = {
            "source_code_dump": source_code_dump,
        }
        documenter_audit_prompt_txt_template = Template(
            PYTHON_JINJA_ENVIRONMENT,
            TemplateFile(Path("documenter_audit_prompt.txt")),
            documenter_audit_propmpt_txt_template_mapping,
        )

        prompt = documenter_audit_prompt_txt_template.contents
        report = await (
            core()
            .llm(model=model, provider=provider)
            .with_system_prompt(self._get_system_prompt(SystemPrompts.DOCUMENT_AUDITOR))
            .with_prompt(prompt)
            .loop()
            .last_reply()
        )

        return report

    @dagger.function(doc="Audit source code docstrings to be used with agent.")
    @dagger.agent
    async def document_audit_agent(
        self,
        base: LLM,
    ) -> LLM:
        workspace = await self._exec_container(self.source, [], PLATFORM_DAGGER_DEFAULT)
        current_node = core().current_node()
        return (
            base
            .with_tools(current_node)
            .with_system_prompt(self._get_system_prompt(SystemPrompts.DOCUMENT_AUDITOR_AGENT))
        )

    @final
    @dagger.function(doc="Audit source code commits through llm.")
    async def commit_audit(
        self,
        model: LLMModelDaggerType = LLM_MODEL_DAGGER_DEFAULT,
        provider: LLMProviderDaggerType = LLM_PROVIDER_DAGGER_DEFAULT,
        platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT,
        last: LastCommitDaggerType = LAST_COMMIT_DAGGER_DEFAULT,
        limit: LimitCommitDaggerType = LIMIT_COMMIT_DAGGER_DEFAULT,
    ) -> str:
        exclude = []
        workspace = await self._exec_container(self.source, exclude, platform)

        limit = 1 if last else limit
        commits = await workspace.directory(".").as_git().head().log(limit=limit)

        commits_data = ""

        for commit in commits:
            commits_data += (
                f"=== COMMIT ===\n"
                f"Commit SHA: {await commit.sha()}\n"
                f"Commit Message: {await commit.message()}\n\n"
                )

        commit_audit_prompt_txt_template_mapping: Mapping = {
            "commits_dump": commits_data,
        }

        print(commit_audit_prompt_txt_template_mapping)
        commit_audit_prompt_txt_template = Template(
            PYTHON_JINJA_ENVIRONMENT,
            TemplateFile(Path("commit_audit_prompt.txt")),
            commit_audit_prompt_txt_template_mapping,
        )

        prompt = commit_audit_prompt_txt_template.contents

        report = await (
            core()
            .llm(model=model, provider=provider)
            .with_system_prompt(self._get_system_prompt(SystemPrompts.COMMIT_AUDITOR))
            .with_prompt(prompt)
            .loop()
            .last_reply()
        )
        return report


    @final
    @dagger.function(doc="Audit commits history to be used with agent.")
    @dagger.agent
    async def commit_audit_agent(
        self,
        base: LLM,
    ) -> LLM:
        workspace = await self._exec_container(self.source, [], PLATFORM_DAGGER_DEFAULT)
        return (
            base
            .with_tools(workspace)
            .with_system_prompt(self._get_system_prompt(SystemPrompts.COMMIT_AUDITOR_AGENT))
        )


sdk_module: Final = Reviewer
