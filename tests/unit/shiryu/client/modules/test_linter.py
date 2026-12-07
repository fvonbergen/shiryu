"""test_linter module."""

import dagger
import pytest
from dagger_clients.core import Platform, core
from unit.shiryu.client.modules.common import PROJECT_NAME_DEFAULT, Paths
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    filter_git_object_paths,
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
        The tester initializer paths.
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
    inputs = test_case.inputs

    init_changeset = await (await Linter.create(ws=inputs.workspace))._init(
        project_name=inputs.project_name,
        is_update=inputs.is_update,
        scm=inputs.scm,
        platform=inputs.platform,
    )
    actual_removed, actual_filtered = filter_git_object_paths(
        tuple(await init_changeset.added_paths())
    )
    expected_removed, expected_filtered = filter_git_object_paths(
        test_case.output.paths
    )

    assert (actual_removed, actual_filtered) == (expected_removed, expected_filtered)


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
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    is_update = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await Linter.create(ws=source.as_workspace()))._init(
        project_name=project_name, is_update=is_update, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    if file is not None:
        init_source = init_source.with_new_file(
            path=str(file.path), contents=file.contents
        )
    await (await Linter.create(ws=init_source.as_workspace())).lint_code(
        platform=platform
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
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    is_update = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await Linter.create(ws=source.as_workspace()))._init(
        project_name=project_name, is_update=is_update, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    if file is not None:
        init_source = init_source.with_new_file(
            path=str(file.path), contents=file.contents
        )
    with pytest.raises(dagger.ExecError) as exc_info:
        await (await Linter.create(ws=init_source.as_workspace())).lint_code(
            platform=platform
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
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    is_update = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await Linter.create(ws=source.as_workspace()))._init(
        project_name=project_name, is_update=is_update, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    if file is not None:
        init_source = init_source.with_new_file(
            path=str(file.path), contents=file.contents
        )
    changeset = await (await Linter.create(ws=init_source.as_workspace())).fix_code(
        platform=platform
    )

    assert tuple(await changeset.added_paths()) == test_case.output.paths


# TODO: add missing lint_documentation, fix_documentation, lint_vcs, fix_vcs tests
