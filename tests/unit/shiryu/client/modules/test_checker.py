"""test_checker module."""

import dagger
import pytest
from dagger_clients.core import Platform, core
from unit.shiryu.client.modules.common import PROJECT_NAME_DEFAULT, Paths
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    filter_git_object_paths,
)

from shiryu.base.module import SCMType
from shiryu.base.utils.dagger.function import ProjectNameType
from shiryu.base.utils.scm.common import SCM
from shiryu.client.modules.checker.module import Checker
from shiryu.client.utils.python import get_package_name_canonical


def checker_init_paths(project_name: ProjectNameType, scm: SCMType) -> Paths:
    """Get checker initializer paths.

    Args:
        project_name: Project name.
        scm: Project Source Code Management (SCM) list to be targeted or configured.

    Returns:
        The tester initializer paths.
    """
    package_name_canonical = get_package_name_canonical(project_name)
    return (
        *((".gitlab/jobs/.checker_check.yml",) if SCM.GITLAB in scm else ()),
        *(
            (
                ".github/actions/",
                ".github/actions/checker_check/",
                ".github/actions/checker_check/action.yml",
            )
            if SCM.GITHUB in scm
            else ()
        ),
        *(f"src/{package_name_canonical}/py.typed", "ty.toml"),
    )


TEST_CASES = build_test_cases_init((checker_init_paths,))


@pytest.mark.asyncio
@pytest.mark.parametrize("test_case", TEST_CASES, ids=lambda test_case: test_case.name)
async def test_cheker_init(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Test checker init function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    inputs = test_case.inputs

    init_changeset = await (await Checker.create(ws=inputs.workspace))._init(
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


@pytest.mark.asyncio
async def test_checker_check(dagger_session: dagger.Session) -> None:
    """Test checker check function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    is_update = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await Checker.create(ws=source.as_workspace()))._init(
        project_name=project_name, is_update=is_update, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    await (await Checker.create(ws=init_source.as_workspace())).check(platform=platform)
