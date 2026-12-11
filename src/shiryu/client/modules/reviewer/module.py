"""Python source and commit reviewer module."""

import asyncio
import json
from enum import StrEnum, unique
from pathlib import Path
from typing import Annotated, Final, final

import dagger
from dagger_clients.core import LLM, Changeset, Workspace, _Arg, _NodeClient, core

from ....base.module import PLATFORM_DAGGER_DEFAULT, ProjectMetadata
from ....base.utils.dagger.metadata import DaggerModuleMetadata
from ....base.utils.template import Template, TemplateFile
from ...context import SDKClientModuleInitContextDirectory
from ...module import SDKClientModule, SDKClientModuleInitializer
from ...utils.path import SOURCE_CODE_FOLDER
from .templates import REVIEWER_JINJA_ENVIRONMENT


@unique
class SystemPrompts(StrEnum):
    """Available reviewer system prompt templates."""

    DOCUMENT_AUDITOR = "document_auditor"
    DOCUMENT_AUDITOR_AGENT = "document_auditor_agent"
    COMMIT_AUDITOR = "commit_auditor"
    COMMIT_AUDITOR_AGENT = "commit_auditor_agent"


LLMModelDaggerType = Annotated[str, dagger.Doc("LLM model used by the audit")]
LLM_MODEL_DAGGER_DEFAULT: Final = "gpt-4.1"

LLMProviderDaggerType = Annotated[
    str,
    dagger.Doc(
        'LLM provider used by the audit, e.g. "github-copilot", "google" or "anthropic"'
    ),
]
LLM_PROVIDER_DAGGER_DEFAULT: Final = "github-copilot"

TargetBranchDaggerType = Annotated[
    str,
    dagger.Doc(
        "Git ref to compare against (e.g. origin/main); only the Python files changed "
        "since then are audited. Empty, audits every Python file"
    ),
]

# TODO: change it to main or the default branch of the repository we decide
TARGET_BRANCH_DAGGER_DEFAULT: Final = "feat/more-features"

LastCommitDaggerType = Annotated[
    bool, dagger.Doc("Whether to only consider the last commit")
]
LAST_COMMIT_DAGGER_DEFAULT: Final = True

LimitCommitDaggerType = Annotated[
    int, dagger.Doc("Limit the number of commits to consider")
]
LIMIT_COMMIT_DAGGER_DEFAULT: Final = 10

# Diff limit per commit to send to the LLM, to save prompt size.
MAX_COMMIT_DIFF_CHARS: Final = 40000


_SYSTEM_PROMPT_TEMPLATE_MAPPING: Final = {
    SystemPrompts.DOCUMENT_AUDITOR: "documenter_audit_system_prompt.txt",
    SystemPrompts.DOCUMENT_AUDITOR_AGENT: "documenter_audit_agent_system_prompt.txt",
    SystemPrompts.COMMIT_AUDITOR: "commit_audit_system_prompt.txt",
    SystemPrompts.COMMIT_AUDITOR_AGENT: "commit_audit_agent_system_prompt.txt",
}

SYSTEM_PROMPT_TEMPLATES: Final = {
    prompt: Template(
        REVIEWER_JINJA_ENVIRONMENT,
        TemplateFile(Path(file_name)),
        {"project_src_path": SOURCE_CODE_FOLDER},
    )
    for prompt, file_name in _SYSTEM_PROMPT_TEMPLATE_MAPPING.items()
}


class ReviewerInitializer(SDKClientModuleInitializer):
    """ReviewerInitializer class."""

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
        return init_context_directory


@dagger.object_type
class Reviewer(SDKClientModule):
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
    @staticmethod
    def _reviewer_node(ws: Workspace) -> _NodeClient:
        """Return this module's reviewer as a Dagger object for agent tools.

        Replaces `current_node()`, which fails under the Dang entrypoint.

        Args:
            ws: Current workspace .

        Returns:
            The reviewer object.
        """
        return _NodeClient(
            core()._select("shiryu", [_Arg("ws", ws)]).select("Shiryu", "reviewer", [])
        )

    @final
    @dagger.function(doc="List the Python source files changed since a Git ref.")
    async def list_changed_files(
        self,
        *,
        target_branch: TargetBranchDaggerType = TARGET_BRANCH_DAGGER_DEFAULT,
    ) -> list[str]:
        """List the Python source files changed since `target_branch`.

        Includes files modified since merge base with `target_branch` and
        untracked files in the source code folder.

        Args:
            target_branch: Git ref to compare against (e.g. main). Empty, returns the
              whole source code folder.

        Returns:
            List of changed Python source files.
        """
        files = [f"{SOURCE_CODE_FOLDER}/"]
        if target_branch:
            workspace = await self._exec_container(
                self.source, [], PLATFORM_DAGGER_DEFAULT
            )
            # TODO: we can get only those methods that have changed instead of the whole
            # file to save LLM tokens.
            changed = await workspace.with_exec(
                [  # Get only the Python files changed since `target_branch`
                    "sh",
                    "-c",
                    (
                        'base=$(git merge-base "$1" HEAD) && '
                        'git diff --name-only --diff-filter=d "$base" -- "$2" && '
                        'git ls-files --others --exclude-standard -- "$2"'
                    ),
                    "sh",
                    target_branch,
                    f"{SOURCE_CODE_FOLDER}/*.py",  # src/*.py
                ]
            ).stdout()
            files = sorted(set(changed.splitlines()))
        return files

    @final
    @dagger.function(
        doc="Read the contents of the specified Python source files with line numbers."
    )
    async def read_sources(self, ws: Workspace, *, files: list[str]) -> str:
        """Read the contents of the specified Python source files with line numbers.

        Reads from the workspace, so an agent sees its own edits.

        Args:
            ws: Workspace, auto-populated by Dagger.
            files: Python files or folders to read, from the repository root.

        Returns:
            Concatenated string of file contents with line numbers.
        """
        source = ws.directory("/", gitignore=True)
        workspace = await self._exec_container(source, [], PLATFORM_DAGGER_DEFAULT)
        # Find all Python files and dump their contents with line numbers for LLM audit
        return await workspace.with_exec(
            [
                "sh",
                "-c",
                (
                    'find "$@" -name "*.py" -exec echo "=== FILE: {} ===" \\; '
                    "-exec awk '{printf \"%d %s\\n\", FNR, $0}' {} \\;"
                ),
                "sh",
                *files,
            ]
        ).stdout()

    @final
    @dagger.function(
        doc="Replace a line range in a file using line numbers from readSources."
    )
    async def edit_file(
        self,
        ws: Workspace,
        *,
        path: str,
        start_line: int,
        end_line: int,
        replacement: str,
    ) -> Changeset:
        """Replace a line range in a file using line numbers from readSources.

        Args:
            ws: Workspace, auto-populated by Dagger.
            path: File path from the repository root.
            start_line: First line to replace, starting at 1.
            end_line: Last line to replace, included.
            replacement: New lines, without line numbers.

        Returns:
            The changes to apply to the workspace.

        Raises:
            ValueError: If the line range is outside the file.
        """
        before = ws.directory(".", include=[path])
        lines = (await before.file(path).contents()).split("\n")
        if not 1 <= start_line <= end_line <= len(lines):
            msg = f"Invalid range {start_line}-{end_line}: file has {len(lines)} lines"
            raise ValueError(msg)
        lines[start_line - 1 : end_line] = replacement.split("\n")
        after = before.with_new_file(path, "\n".join(lines))
        return after.changes(before)

    @final
    @dagger.function(doc="Show the last commits with their SHA, full message and diff.")
    async def read_commits(self, ws: Workspace, *, limit: int = 1) -> str:
        """Show the last commits with their SHA, full message and diff.

        Each diff is against the commit's first parent, and is truncated when it
        is longer than `MAX_COMMIT_DIFF_CHARS`.

        Args:
            ws: Workspace, auto-populated by Dagger.
            limit: Number of commits to show, starting from HEAD.

        Returns:
            The SHA, message and diff of each commit.
        """
        commits = await ws.git().head().log(limit=limit)
        commits_data = ""
        for commit in commits:
            diff = await commit.changes().as_patch().contents()
            if len(diff) > MAX_COMMIT_DIFF_CHARS:
                diff_len = len(diff) - MAX_COMMIT_DIFF_CHARS
                diff = (
                    f"{diff[:MAX_COMMIT_DIFF_CHARS]}\n"
                    f"[DIFF TRUNCATED: {diff_len} more characters]"
                )
            commit_sha, commit_message = await asyncio.gather(
                commit.sha(), commit.message()
            )
            commits_data += (
                f"=== COMMIT ===\n"
                f"Commit SHA: {commit_sha}\n"
                f"Commit Message: {commit_message}\n"
                f"Commit Diff:\n{diff}\n\n"
            )
        return commits_data

    @final
    @dagger.function(doc="Audit source code docstrings.")
    async def document_audit(
        self,
        ws: Workspace,
        *,
        model: LLMModelDaggerType = LLM_MODEL_DAGGER_DEFAULT,
        provider: LLMProviderDaggerType = LLM_PROVIDER_DAGGER_DEFAULT,
        target_branch: TargetBranchDaggerType = TARGET_BRANCH_DAGGER_DEFAULT,
    ) -> str:
        """Run LLM audit on source code docstrings.

        Args:
            ws: Workspace, auto-populated by Dagger.
            model: The LLM model.
            provider: The LLM provider.
            target_branch: Git ref to diff against (e.g., main); audits only changed
                Python files, or all if empty.

        Returns:
            JSON audit report.
        """
        if not (files := await self.list_changed_files(target_branch=target_branch)):
            return json.dumps(
                {
                    "summary": {
                        "total_files": 0,
                        "total_issues": 0,
                        "health_score": 100,
                    },
                    "issues": [],
                }
            )

        # Extract source code context before calling LLM
        source_code_dump = await self.read_sources(ws, files=files)

        documenter_audit_propmpt_txt_template_mapping = {
            "source_code_dump": source_code_dump,
        }
        documenter_audit_prompt_txt_template = Template(
            REVIEWER_JINJA_ENVIRONMENT,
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
    async def document_audit_agent(self, base: LLM, ws: Workspace) -> LLM:
        """Docstring audit agent.

        Args:
            base: The conversation to extend.
            ws: Workspace, auto-populated by Dagger.

        Returns:
            The conversation with the reviewer tools and the audit instructions.
        """
        return base.with_tools(
            self._reviewer_node(ws), except_=["documentAudit", "commitAudit"]
        ).with_system_prompt(
            self._get_system_prompt(SystemPrompts.DOCUMENT_AUDITOR_AGENT)
        )

    @final
    @dagger.function(doc="Audit source code commits through llm.")
    async def commit_audit(
        self,
        ws: Workspace,
        model: LLMModelDaggerType = LLM_MODEL_DAGGER_DEFAULT,
        provider: LLMProviderDaggerType = LLM_PROVIDER_DAGGER_DEFAULT,
        last: LastCommitDaggerType = LAST_COMMIT_DAGGER_DEFAULT,
        limit: LimitCommitDaggerType = LIMIT_COMMIT_DAGGER_DEFAULT,
    ) -> str:
        """Run LLM audit on commit messages.

        Args:
            ws: Workspace, auto-populated by Dagger.
            model: The LLM model.
            provider: The LLM provider.
            last: Whether to only consider the last commit.
            limit: Number of commits to consider when `last` is false.

        Returns:
            JSON audit report.
        """
        commits_data = await self.read_commits(ws, limit=1 if last else limit)

        commit_audit_prompt_txt_template_mapping = {
            "commits_dump": commits_data,
        }

        commit_audit_prompt_txt_template = Template(
            REVIEWER_JINJA_ENVIRONMENT,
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
    async def commit_audit_agent(self, base: LLM, ws: Workspace) -> LLM:
        """Commit audit agent.

        Args:
            base: The conversation to extend.
            ws: Workspace, auto-populated by Dagger.

        Returns:
            The conversation with the reviewer tools and the audit instructions.
        """
        return base.with_tools(
            self._reviewer_node(ws), except_=["documentAudit", "commitAudit"]
        ).with_system_prompt(
            self._get_system_prompt(SystemPrompts.COMMIT_AUDITOR_AGENT)
        )


sdk_module: Final = Reviewer
