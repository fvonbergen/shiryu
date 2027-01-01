"""init module."""

import re
from collections.abc import Callable
from itertools import chain, product
from typing import NamedTuple, final

from dagger_clients.core import Platform, Workspace, core
from unit.shiryu.client.modules.common import (
    PROJECT_NAME_DEFAULT,
    DirectoryOutput,
    Paths,
    ignore_pytest,
)

from shiryu._package import SDK_PACKAGE_NAME
from shiryu.base.module import OverwriteType, PlatformType, SCMType
from shiryu.base.utils.dagger.function import ProjectNameType
from shiryu.base.utils.scm.common import SCM
from shiryu.client.module import SDKClientModule
from shiryu.client.utils.python import get_package_name_canonical


@final
class TestCaseInitInputs(NamedTuple):
    """TestCaseInitInputs class."""

    workspace: Workspace
    project_name: ProjectNameType
    overwrite: OverwriteType
    scm: SCMType
    platform: PlatformType


@final
@ignore_pytest
class TestCaseInit(NamedTuple):
    """TestCaseInit class."""

    name: str
    inputs: TestCaseInitInputs
    output: DirectoryOutput


def __python_init_paths(project_name: ProjectNameType, scm: SCMType) -> Paths:
    """Get python initializer paths.

    Args:
        project_name: Project name.
        scm: Project Source Code Management (SCM) list to be targeted or configured.

    Returns:
        The python initializer paths.
    """
    package_name_canonical = get_package_name_canonical(project_name)
    return (
        ".git/",
        ".git/COMMIT_EDITMSG",
        ".git/HEAD",
        ".git/branches/",
        ".git/config",
        ".git/description",
        ".git/hooks/",
        ".git/hooks/applypatch-msg.sample",
        ".git/hooks/commit-msg.sample",
        ".git/hooks/fsmonitor-watchman.sample",
        ".git/hooks/post-update.sample",
        ".git/hooks/pre-applypatch.sample",
        ".git/hooks/pre-commit.sample",
        ".git/hooks/pre-merge-commit.sample",
        ".git/hooks/pre-push.sample",
        ".git/hooks/pre-rebase.sample",
        ".git/hooks/pre-receive.sample",
        ".git/hooks/prepare-commit-msg.sample",
        ".git/hooks/push-to-checkout.sample",
        ".git/hooks/sendemail-validate.sample",
        ".git/hooks/update.sample",
        ".git/info/",
        ".git/info/exclude",
        ".git/logs/",
        ".git/logs/HEAD",
        ".git/logs/refs/",
        ".git/logs/refs/heads/",
        ".git/logs/refs/heads/main",
        ".git/objects/",
        # Dummy Git objects placeholder that will match the ones generated.
        ".git/objects/00/",
        ".git/objects/00/00000000000000000000000000000000000000",
        ".git/objects/01/",
        ".git/objects/01/00000000000000000000000000000000000000",
        ".git/objects/info/",
        ".git/objects/pack/",
        ".git/refs/",
        ".git/refs/heads/",
        ".git/refs/heads/main",
        ".git/refs/tags/",
        ".gitignore",
        *(
            (
                ".gitlab-ci.yml",
                ".gitlab/",
                ".gitlab/jobs/",
                ".gitlab/jobs/.dagger.yml",
                ".gitlab/jobs/.generate_stale.yml",
                ".gitlab/stages/",
                ".gitlab/stages/deploy.yml",
                ".gitlab/stages/publish.yml",
                ".gitlab/stages/quality.yml",
                ".gitlab/stages/release.yml",
            )
            if SCM.GITLAB in scm
            else (
                ".github/",
                ".github/actions/generate_stale/",
                ".github/actions/generate_stale/action.yml",
                ".github/workflows/",
                ".github/workflows/deploy.yml",
                ".github/workflows/publish.yml",
                ".github/workflows/quality.yml",
                ".github/workflows/release.yml",
            )
        ),
        f".{SDK_PACKAGE_NAME}.lock",
        "CHANGELOG.md",
        "LICENSE",
        "README.md",
        "pyproject.toml",
        "src/",
        f"src/{package_name_canonical}/",
        f"src/{package_name_canonical}/__init__.py",
        "uv.lock",
        "uv.toml",
    )


type ModulesInitPathsCallable = Callable[[ProjectNameType, SCMType], Paths]


def __expected_paths(
    project_name: ProjectNameType,
    scm: SCMType,
    modules_init_paths_functions: tuple[ModulesInitPathsCallable, ...],
) -> Paths:
    """Get the module init expected paths.

    Args:
        project_name: Project name.
        scm: Project Source Code Management (SCM) list to be targeted or configured.
        modules_init_paths_functions: Callable functions to generate module
            initialization paths.

    Returns:
        The module init expected paths.
    """
    return tuple(
        sorted(
            (
                *__python_init_paths(project_name, scm),
                *set(
                    chain.from_iterable(
                        module_init_paths_function(project_name, scm)
                        for module_init_paths_function in modules_init_paths_functions
                    )
                ),
            )
        )
    )


def build_test_cases_init(
    modules_init_paths_functions: tuple[ModulesInitPathsCallable, ...],
) -> tuple[TestCaseInit, ...]:
    """Builds the test cases used for testing init calls.

    Args:
        modules_init_paths_functions: Callable functions to generate module
        |initialization paths.

    Returns:
        The test cases.
    """
    workspace = core().directory().as_workspace()
    # TODO: tests against more project names (e.g. test, test-test, etc.)
    project_name = PROJECT_NAME_DEFAULT
    platform = Platform("linux/amd64")
    overwrite_options = (False, True)
    scm_options = (SCM.GITHUB, SCM.GITLAB)
    test_cases_inputs = tuple(
        TestCaseInitInputs(
            workspace=workspace,
            project_name=project_name,
            overwrite=overwrite,
            scm=[scm],
            platform=platform,
        )
        for overwrite, scm in product(overwrite_options, scm_options)
    )
    return tuple(
        TestCaseInit(
            name=f"overwrite={test_case_init_inputs.overwrite},scm={list(test_case_init_inputs.scm)}",
            inputs=test_case_init_inputs,
            output=DirectoryOutput(
                paths=__expected_paths(
                    test_case_init_inputs.project_name,
                    test_case_init_inputs.scm,
                    modules_init_paths_functions,
                )
            ),
        )
        for test_case_init_inputs in test_cases_inputs
    )


type FilteredPaths = tuple[tuple[int, ...], Paths]


def filter_git_object_paths(paths: Paths) -> FilteredPaths:
    """Filter out Git object paths and return removed indices and kept paths.

    Git objects will change after any generated file is added. For this git objects
    paths are filtered, but indices are matched. Placeholders are left for the expected
    paths.

    Args:
        paths: Sequence or iterable of repository paths.
        pattern: Compiled regex matching paths to remove.

    Returns:
        Tuple of `(removed_indices, remaining_paths)` in original order.
    """
    git_object_path_patterns = frozenset(
        {
            re.compile(r"^\.git/objects/[a-f0-9]{2}/$"),
            re.compile(r"^\.git/objects/[a-f0-9]{2}/[a-f0-9]{38}$"),
        }
    )
    removed_indices: list[int] = []
    remaining_paths: list[str] = []

    for index, path in enumerate(paths):
        if any(pattern.fullmatch(path) for pattern in git_object_path_patterns):
            removed_indices.append(index)
        else:
            remaining_paths.append(path)

    return tuple(removed_indices), tuple(remaining_paths)


async def init_paths(
    module: type[SDKClientModule], test_case: TestCaseInit
) -> tuple[FilteredPaths, FilteredPaths]:
    """Get the actual and expected paths of a module init.

    Args:
        module: The SDK module to initialize.
        test_case: A test case.
    """
    inputs = test_case.inputs

    init_changeset = await (await module.create(ws=inputs.workspace))._init(
        project_name=inputs.project_name,
        overwrite=inputs.overwrite,
        scm=inputs.scm,
        platform=inputs.platform,
    )
    return (
        filter_git_object_paths(tuple(await init_changeset.added_paths())),
        filter_git_object_paths(test_case.output.paths),
    )
