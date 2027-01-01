"""test_linter module."""

from contextlib import nullcontext

import dagger
import pytest
from unit.shiryu.client.modules.common import (
    PLATFORM_DEFAULT,
    Paths,
    commit_command,
    new_project,
    run_commands,
)
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    init_paths,
)
from unit.shiryu.client.modules.linter import (
    TestCaseFixCodeSuccess,
    TestCaseLintCodeFailure,
    TestCaseLintCodeSuccess,
    build_test_cases_linter_fix_code_success,
    build_test_cases_linter_lint_code_failure,
    build_test_cases_linter_lint_code_success,
)

from shiryu.base.module import SCMType
from shiryu.base.utils.dagger.function import ProjectNameType
from shiryu.base.utils.scm.common import SCM
from shiryu.client.modules.linter.module import Linter


def linter_init_paths(project_name: ProjectNameType, scm: SCMType) -> Paths:
    """Get linter initializer paths.

    Args:
        project_name: Project name.
        scm: Project Source Code Management (SCM) list to be targeted or configured.

    Returns:
        The linter initializer paths.
    """
    return (
        *(
            (
                ".gitlab/jobs/.linter_lint_code.yml",
                ".gitlab/jobs/.linter_lint_documentation.yml",
                ".gitlab/jobs/.linter_lint_vcs.yml",
            )
            if SCM.GITLAB in scm
            else ()
        ),
        *(
            (
                ".github/actions/",
                ".github/actions/linter_lint_code/",
                ".github/actions/linter_lint_code/action.yml",
                ".github/actions/linter_lint_documentation/",
                ".github/actions/linter_lint_documentation/action.yml",
                ".github/actions/linter_lint_vcs/",
                ".github/actions/linter_lint_vcs/action.yml",
            )
            if SCM.GITHUB in scm
            else ()
        ),
        *(".pymarkdown.toml", "cchk.toml", "ruff.toml"),
    )


TEST_CASES = build_test_cases_init((linter_init_paths,))


@pytest.mark.asyncio
@pytest.mark.parametrize("test_case", TEST_CASES, ids=lambda test_case: test_case.name)
async def test_linter_init(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Test linter init function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    actual, expected = await init_paths(Linter, test_case)

    assert actual == expected


TEST_CASES_LINTER_LINT_CODE_SUCCESS = build_test_cases_linter_lint_code_success()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "test_case",
    TEST_CASES_LINTER_LINT_CODE_SUCCESS,
    ids=lambda test_case: test_case.name,
)
async def test_linter_lint_code_success(
    dagger_session: dagger.Session, test_case: TestCaseLintCodeSuccess
) -> None:
    """Test linter lint code function module success calls.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    file = test_case.inputs.file
    init_source = await new_project(Linter)
    if file is not None:
        init_source = init_source.with_new_file(
            path=str(file.path), contents=file.contents
        )
    await (await Linter.create(ws=init_source.as_workspace())).lint_code(
        platform=PLATFORM_DEFAULT
    )


TEST_CASES_LINTER_LINT_CODE_FAILURE = build_test_cases_linter_lint_code_failure()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "test_case",
    TEST_CASES_LINTER_LINT_CODE_FAILURE,
    ids=lambda test_case: test_case.name,
)
async def test_linter_lint_code_failure(
    dagger_session: dagger.Session, test_case: TestCaseLintCodeFailure
) -> None:
    """Test linter lint code function module failure calls.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    file = test_case.inputs.file
    init_source = await new_project(Linter)
    if file is not None:
        init_source = init_source.with_new_file(
            path=str(file.path), contents=file.contents
        )
    with pytest.raises(dagger.ExecError) as exc_info:
        await (await Linter.create(ws=init_source.as_workspace())).lint_code(
            platform=PLATFORM_DEFAULT
        )

    assert str(exc_info.value.stdout) == test_case.output.expected_stdout


TEST_CASES_LINTER_FIX_CODE_SUCCESS = build_test_cases_linter_fix_code_success()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "test_case",
    TEST_CASES_LINTER_FIX_CODE_SUCCESS,
    ids=lambda test_case: test_case.name,
)
async def test_linter_fix_success(
    dagger_session: dagger.Session, test_case: TestCaseFixCodeSuccess
) -> None:
    """Test linter fix code function module success calls.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    file = test_case.inputs.file
    init_source = await new_project(Linter)
    if file is not None:
        init_source = init_source.with_new_file(
            path=str(file.path), contents=file.contents
        )
    changeset = await (await Linter.create(ws=init_source.as_workspace())).fix_code(
        platform=PLATFORM_DEFAULT
    )

    assert tuple(await changeset.added_paths()) == test_case.output.paths


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("readme", "valid"),
    [("# Title\n", True), ("# Title\n\n# Other title\n", False)],
    ids=["valid", "invalid"],
)
async def test_linter_lint_documentation(
    dagger_session: dagger.Session, readme: str, valid: bool
) -> None:
    """Test the documentation linter.

    Args:
        dagger_session: The active Dagger engine session fixture.
        readme: Contents of the README.md file.
        valid: Whether the linter has to succeed.
    """
    init_source = (
        (await new_project(Linter))
        .with_new_file("README.md", readme)
        .with_new_file("docs/index.md", "# Title\n")
    )
    linter = await Linter.create(ws=init_source.as_workspace())
    expectation = nullcontext() if valid else pytest.raises(dagger.QueryError)

    with expectation:
        await linter.lint_documentation(platform=PLATFORM_DEFAULT)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("message", "valid"),
    [("feat: add thing", True), ("added a thing", False)],
    ids=["valid", "invalid"],
)
async def test_linter_lint_vcs(
    dagger_session: dagger.Session, message: str, valid: bool
) -> None:
    """Test the VCS linter.

    Args:
        dagger_session: The active Dagger engine session fixture.
        message: Message of the last commit.
        valid: Whether the linter has to succeed.
    """
    init_source = await run_commands(await new_project(Linter), commit_command(message))
    linter = await Linter.create(ws=init_source.as_workspace())
    expectation = nullcontext() if valid else pytest.raises(dagger.QueryError)

    with expectation:
        await linter.lint_vcs(platform=PLATFORM_DEFAULT)
