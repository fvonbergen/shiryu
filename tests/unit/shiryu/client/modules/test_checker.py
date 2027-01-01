"""test_checker module."""

import dagger
import pytest
from unit.shiryu.client.modules.common import PLATFORM_DEFAULT, Paths, new_project
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    init_paths,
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
        The checker initializer paths.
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
async def test_checker_init(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Test checker init function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    actual, expected = await init_paths(Checker, test_case)

    assert actual == expected


@pytest.mark.asyncio
async def test_checker_check(dagger_session: dagger.Session) -> None:
    """Test checker check function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = await new_project(Checker)
    await (await Checker.create(ws=init_source.as_workspace())).check(
        platform=PLATFORM_DEFAULT
    )
