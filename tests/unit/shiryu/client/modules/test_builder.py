"""test_builder module."""

import re

import dagger
import pytest
from dagger_clients.core import Platform, core
from unit.shiryu.client.modules.common import PROJECT_NAME_DEFAULT, Paths
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    filter_git_object_paths,
)

from shiryu.base.module import PROJECT_VERSION_DEFAULT, SCMType
from shiryu.base.utils.dagger.function import ProjectNameType
from shiryu.base.utils.scm.common import SCM
from shiryu.client.modules.builder.module import Builder
from shiryu.client.utils.python import get_package_name_canonical


def builder_init_paths(project_name: ProjectNameType, scm: SCMType) -> Paths:
    """Get builder initializer paths.

    Args:
        project_name: Project name.
        scm: Project Source Code Management (SCM) list to be targeted or configured.

    Returns:
        The builder initializer paths.
    """
    return (
        *(
            (
                ".gitlab/jobs/.builder_publish.yml",
                ".gitlab/jobs/.builder_test.yml",
            )
            if SCM.GITLAB in scm
            else ()
        ),
        *(
            (
                ".github/actions/",
                ".github/actions/builder_publish/",
                ".github/actions/builder_publish/action.yml",
                ".github/actions/builder_test/",
                ".github/actions/builder_test/action.yml",
            )
            if SCM.GITHUB in scm
            else ()
        ),
    )


TEST_CASES = build_test_cases_init((builder_init_paths,))


@pytest.mark.asyncio
@pytest.mark.parametrize("test_case", TEST_CASES, ids=lambda test_case: test_case.name)
async def test_builder_init(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Test builder init function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    inputs = test_case.inputs

    init_changeset = await (await Builder.create(ws=inputs.workspace))._init(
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
async def test_builder_build(dagger_session: dagger.Session) -> None:
    """Test builder build function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    is_update = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    package_name_canonical = get_package_name_canonical(project_name)
    platform = Platform("linux/amd64")

    init_changeset = await (await Builder.create(ws=source.as_workspace()))._init(
        project_name=project_name, is_update=is_update, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    build_directory = await (await Builder.create(ws=init_source.as_workspace())).build(
        platform=platform
    )
    version = re.escape(PROJECT_VERSION_DEFAULT)
    expected_entries_patterns = (
        "^dist/$",
        "^dist/linux/$",
        "^dist/linux/amd64/$",
        r"^dist/linux/amd64/\.gitignore$",
        rf"^dist/linux/amd64/{package_name_canonical}-{version}-py3-none-any\.whl$",
        rf"^dist/linux/amd64/{package_name_canonical}-{version}\.tar\.gz$",
    )
    for entry, pattern in zip(
        await build_directory.glob("**/*"), expected_entries_patterns, strict=True
    ):
        assert re.compile(pattern).fullmatch(entry), (
            f"Failed matching '{entry}' against '{pattern}'"
        )


@pytest.mark.asyncio
async def test_builder_test(dagger_session: dagger.Session) -> None:
    """Test builder test function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    is_update = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await Builder.create(ws=source.as_workspace()))._init(
        project_name=project_name, is_update=is_update, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    await (await Builder.create(ws=init_source.as_workspace())).test(platform=platform)
