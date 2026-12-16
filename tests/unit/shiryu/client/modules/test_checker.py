"""test_checker module."""

import tomllib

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
        override=inputs.override,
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
async def test_checker_init_merges_existing_pyproject(
    dagger_session: dagger.Session,
) -> None:
    """Keep existing pyproject settings and add Shiryu metadata on generate."""
    project_toml = """\
[project]
name = "existing-project"
version = "1.2.3"
dependencies = ["packaging>=23.2"]

[dependency-groups]
checker = ["ty>=0.0.108"]

[tool.ruff]
line-length = 120
"""
    source = (
        core()
        .directory()
        .with_new_file("pyproject.toml", project_toml)
        .with_new_file(
            "uv.toml",
            'resolution = "lowest-direct"\n'
            '[audit]\nignore = ["GHSA-xxxx-xxxx-xxxx"] # Keep audit exceptions\n',
        )
        .with_new_file("ty.toml", '[src]\ninclude = ["custom"] # Keep paths\n')
        .with_new_file("ruff.toml", "line-length = 120\n")
        .with_new_file("uv.lock", 'version = 1\nrequires-python = ">=3.8"\n')
    )
    init_changeset = await (await Checker.create(ws=source.as_workspace()))._init(
        project_name=PROJECT_NAME_DEFAULT,
        override=False,
        scm=[SCM.GITLAB],
        platform=Platform("linux/amd64"),
    )
    initialized_source = source.with_changes(init_changeset)
    generated_pyproject = tomllib.loads(
        await initialized_source.file("pyproject.toml").contents()
    )

    expected_line_length = 120
    assert generated_pyproject["project"]["name"] == "existing-project"
    assert generated_pyproject["project"]["version"] == "1.2.3"
    assert generated_pyproject["project"]["dependencies"] == ["packaging>=23.2"]
    assert generated_pyproject["tool"]["ruff"]["line-length"] == expected_line_length
    assert generated_pyproject["dependency-groups"]["checker"] == ["ty>=0.0.108"]
    uv_contents = await initialized_source.file("uv.toml").contents()
    assert tomllib.loads(uv_contents)["audit"]["ignore"] == ["GHSA-xxxx-xxxx-xxxx"]
    assert "# Keep audit exceptions" in uv_contents
    ty_contents = await initialized_source.file("ty.toml").contents()
    assert tomllib.loads(ty_contents) == {
        "src": {"include": ["custom"]},
        "environment": {"extra-paths": ["src"]},
    }
    assert "# Keep paths" in ty_contents
    assert (
        await initialized_source.file("ruff.toml").contents() == "line-length = 120\n"
    )
    lock_contents = tomllib.loads(await initialized_source.file("uv.lock").contents())
    assert any(
        package["name"] == "existing-project" for package in lock_contents["package"]
    )
    assert any(
        package["name"] == "packaging" and package["version"] == "23.2"
        for package in lock_contents["package"]
    )


@pytest.mark.asyncio
async def test_checker_init_locks_existing_local_dependency(
    dagger_session: dagger.Session,
) -> None:
    """Resolve local dependencies using the source files during lock generation."""
    source = (
        core()
        .directory()
        .with_new_file(
            "pyproject.toml",
            '[project]\nname = "test-project"\nversion = "1.0.0"\n'
            'dependencies = ["local-package"]\n'
            '[tool.uv.sources]\nlocal-package = { path = "packages/local-package" }\n',
        )
        .with_new_file(
            "packages/local-package/pyproject.toml",
            '[project]\nname = "local-package"\nversion = "2.0.0"\n',
        )
    )

    changes = await (await Checker.create(ws=source.as_workspace()))._init(
        project_name=PROJECT_NAME_DEFAULT,
        override=False,
        scm=[SCM.GITLAB],
        platform=Platform("linux/amd64"),
    )
    result = source.with_changes(changes)
    lock_contents = tomllib.loads(await result.file("uv.lock").contents())
    assert any(
        package["name"] == "local-package" and package["version"] == "2.0.0"
        for package in lock_contents["package"]
    )


@pytest.mark.asyncio
async def test_checker_check(dagger_session: dagger.Session) -> None:
    """Test checker check function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    override = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await Checker.create(ws=source.as_workspace()))._init(
        project_name=project_name, override=override, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    await (await Checker.create(ws=init_source.as_workspace())).check(platform=platform)
