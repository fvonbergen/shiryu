"""test_auditor module."""

import dagger
import pytest
from unit.shiryu.client.modules.common import Paths
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    filter_git_object_paths,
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


TEST_CASES_AUDITOR_INIT = build_test_cases_init((auditor_init_paths,))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "test_case", TEST_CASES_AUDITOR_INIT, ids=lambda test_case: test_case.name
)
async def test_auditor_init(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Test auditor init function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    inputs = test_case.inputs

    init_changeset = await (await Auditor.create(ws=inputs.workspace))._init(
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


# TODO: add missing audit tests
