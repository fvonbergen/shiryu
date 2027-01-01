"""common module."""

from typing import Any, Final, NamedTuple, final

from dagger_clients.core import Directory, Platform, core

from shiryu.base.utils.dagger.client import container_git
from shiryu.base.utils.scm.common import SCM
from shiryu.client.module import SDKClientModule

PROJECT_NAME_DEFAULT: Final = "no-project-name"
PLATFORM_DEFAULT: Final = Platform("linux/amd64")

type Paths = tuple[str, ...]


async def new_project(module: type[SDKClientModule]) -> Directory:
    """Create a project with the files of a first generate.

    Args:
        module: The SDK module that initializes the project.

    Returns:
        The project directory.
    """
    source = core().directory()
    init_changeset = await (await module.create(ws=source.as_workspace()))._init(
        project_name=PROJECT_NAME_DEFAULT,
        overwrite=False,
        scm=[SCM.GITHUB, SCM.GITLAB],
        platform=PLATFORM_DEFAULT,
    )
    return source.with_changes(init_changeset)


async def run_commands(project: Directory, *commands: list[str]) -> Directory:
    """Run commands in a project.

    Args:
        project: Project directory.
        commands: Commands to run.

    Returns:
        The project directory after running the commands.
    """
    audit_file = await SDKClientModule._container_security_audit_file(project)
    container = (await container_git(PLATFORM_DEFAULT, audit_file)).with_directory(
        ".", project
    )
    for command in commands:
        container = container.with_exec(command)
    return await container.directory(".").sync()


def commit_command(message: str) -> list[str]:
    """Command that creates an empty commit.

    Args:
        message: Commit message.

    Returns:
        The Git command.
    """
    return [
        "git",
        "-c",
        "user.name=Dev",
        "-c",
        "user.email=dev@shiryu.dev",
        "commit",
        "--allow-empty",
        f"--message={message}",
    ]


@final
class DirectoryOutput(NamedTuple):
    """DirectoryOutput class."""

    paths: Paths


def ignore_pytest[T: type](cls: T) -> T:
    """Mark a class to be ignored by pytest's test collection.

    Args:
        cls: The class to shield from pytest.

    Returns:
        The input class with `__test__ = False` dynamically applied.
    """
    target: Any = cls
    target.__test__ = False
    return cls
