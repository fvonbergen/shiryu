"""test_auditor module."""

import dagger
import pytest
from unit.shiryu.client.modules.common import Paths
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    init_paths,
)

from shiryu.base.module import SCMType
from shiryu.base.utils.dagger.function import ProjectNameType
from shiryu.base.utils.scm.common import SCM
from shiryu.client.modules.auditor.module import Auditor


def auditor_init_paths(project_name: ProjectNameType, scm: SCMType) -> Paths:
    """Get auditor initializer paths.

    Args:
        project_name: Project name.
        scm: Project Source Code Management (SCM) list to be targeted or configured.

    Returns:
        The auditor initializer paths.
    """
    return (
        *((".gitlab/jobs/.auditor_audit.yml",) if SCM.GITLAB in scm else ()),
        *(
            (
                ".github/actions/",
                ".github/actions/auditor_audit/",
                ".github/actions/auditor_audit/action.yml",
            )
            if SCM.GITHUB in scm
            else ()
        ),
    )


TEST_CASES = build_test_cases_init((auditor_init_paths,))


@pytest.mark.asyncio
@pytest.mark.parametrize("test_case", TEST_CASES, ids=lambda test_case: test_case.name)
async def test_auditor_init(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Test auditor init function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    actual, expected = await init_paths(Auditor, test_case)

    assert actual == expected


# TODO: add missing audit tests
