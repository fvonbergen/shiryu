"""test_builder module."""

import re

import dagger
import pytest
from unit.shiryu.client.modules.common import (
    PLATFORM_DEFAULT,
    PROJECT_NAME_DEFAULT,
    Paths,
    new_project,
)
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    init_paths,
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
    actual, expected = await init_paths(Builder, test_case)
    assert actual == expected


@pytest.mark.asyncio
async def test_builder_build(dagger_session: dagger.Session) -> None:
    """Test builder build function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = await new_project(Builder)
    build_directory = await (await Builder.create(ws=init_source.as_workspace())).build(
        platform=PLATFORM_DEFAULT
    )
    version = re.escape(PROJECT_VERSION_DEFAULT)
    package_name_canonical = get_package_name_canonical(PROJECT_NAME_DEFAULT)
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
    init_source = await new_project(Builder)
    await (await Builder.create(ws=init_source.as_workspace())).test(
        platform=PLATFORM_DEFAULT
    )
