"""test_module_init module."""

import dagger
import pytest
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    filter_git_object_paths,
)
from unit.shiryu.client.modules.test_auditor import auditor_init_paths
from unit.shiryu.client.modules.test_builder import builder_init_paths
from unit.shiryu.client.modules.test_checker import checker_init_paths
from unit.shiryu.client.modules.test_documenter import documenter_init_paths
from unit.shiryu.client.modules.test_linter import linter_init_paths
from unit.shiryu.client.modules.test_releaser import releaser_init_paths
from unit.shiryu.client.modules.test_tester import _tester_init_paths

from shiryu.client import SDKClient
from shiryu.client.utils.python import get_package_name_canonical

TEST_CASES = build_test_cases_init(
    (
        auditor_init_paths,
        builder_init_paths,
        checker_init_paths,
        documenter_init_paths,
        linter_init_paths,
        releaser_init_paths,
        _tester_init_paths,
    )
)


@pytest.mark.asyncio
@pytest.mark.parametrize("test_case", TEST_CASES, ids=lambda test_case: test_case.name)
async def test_sdk_client_generate(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Test SDKClient generate function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    inputs = test_case.inputs

    init_changeset = await (await SDKClient.create(ws=inputs.workspace)).generate(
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
@pytest.mark.parametrize("test_case", TEST_CASES, ids=lambda test_case: test_case.name)
async def test_sdk_client_generate_honors_modified_pyproject(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Verify generate honors updated pyproject.toml metadata on a built directory.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    inputs = test_case.inputs

    init_changeset = await (await SDKClient.create(ws=inputs.workspace)).generate(
        project_name=inputs.project_name,
        is_update=inputs.is_update,
        scm=inputs.scm,
        platform=inputs.platform,
    )

    package_name = "dumb-dumber"
    package_name_canonical = get_package_name_canonical(package_name)
    updated_pyproject = f"""\
[project]
name = "{package_name}"
version = "9.9.9"
authors = [
    {{ name = "Dumb Dumber", email = "dd@no-reply.com" }},
]
"""
    modified_workspace = inputs.workspace.with_changes(init_changeset).with_new_file(
        "pyproject.toml", updated_pyproject
    )

    second_changeset = await (await SDKClient.create(ws=modified_workspace)).generate(
        project_name=inputs.project_name,
        is_update=inputs.is_update,
        scm=inputs.scm,
        platform=inputs.platform,
    )

    added_paths = await second_changeset.added_paths()
    assert added_paths == [
        f"src/{package_name_canonical}/",
        f"src/{package_name_canonical}/__init__.py",
        f"src/{package_name_canonical}/py.typed",
    ]
