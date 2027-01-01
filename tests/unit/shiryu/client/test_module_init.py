"""test_module_init module."""

import tomllib

import dagger
import pytest
from dagger_clients.core import Changeset, Directory, core
from unit.shiryu.client.modules.common import (
    PLATFORM_DEFAULT,
    PROJECT_NAME_DEFAULT,
    new_project,
)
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

from shiryu.base.module import ProjectAuthor
from shiryu.base.utils.dagger.client import container_git
from shiryu.base.utils.scm.common import SCM
from shiryu.base.utils.sync import LOCK_FILE, dump_lock, load_lock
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
        overwrite=inputs.overwrite,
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
        overwrite=inputs.overwrite,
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
        overwrite=inputs.overwrite,
        scm=inputs.scm,
        platform=inputs.platform,
    )

    added_paths = await second_changeset.added_paths()
    assert added_paths == [
        f"src/{package_name_canonical}/",
        f"src/{package_name_canonical}/__init__.py",
        f"src/{package_name_canonical}/py.typed",
    ]


async def _generate(directory: Directory, overwrite: bool) -> Changeset:
    """Run generate on a project, for GitHub and GitLab.

    Args:
        directory: Project directory.
        overwrite: Whether to replace the existing files with the generated ones.

    Returns:
        The changes made by generate.
    """
    client = await SDKClient.create(ws=directory.as_workspace())
    return await client.generate(
        project_name=PROJECT_NAME_DEFAULT,
        overwrite=overwrite,
        scm=[SCM.GITHUB, SCM.GITLAB],
        platform=PLATFORM_DEFAULT,
    )


@pytest.mark.asyncio
async def test_generate_keeps_user_changes(dagger_session: dagger.Session) -> None:
    """Test that edited files are kept and deleted files are created again.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    project = await new_project(SDKClient)
    project = project.with_new_file("README.md", "# Mine\n").without_file("ruff.toml")

    changeset = await _generate(project, False)

    assert await changeset.added_paths() == ["ruff.toml"]
    assert await changeset.modified_paths() == []


@pytest.mark.asyncio
async def test_generate_update_files(dagger_session: dagger.Session) -> None:
    """Test that a file changed by Shiryu, and not by the user, is updated.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    project = await new_project(SDKClient)
    generated = await project.file("ruff.toml").contents()
    # Pretend that an older version of Shiryu generated the file.
    old = f"{generated}# Old line.\n"
    lock = load_lock(await project.file(LOCK_FILE).contents())
    project = project.with_new_file("ruff.toml", old).with_new_file(
        LOCK_FILE, dump_lock(lock | {"ruff.toml": old})
    )

    changeset = await _generate(project, False)

    updated = project.with_changes(changeset)
    assert await updated.file("ruff.toml").contents() == generated


@pytest.mark.asyncio
async def test_generate_locks_user_dependencies(dagger_session: dagger.Session) -> None:
    """Test that `uv.lock` follows the dependencies of the merged pyproject.toml.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    project = await new_project(SDKClient)
    pyproject = await project.file("pyproject.toml").contents()
    assert "dependencies = []" in pyproject
    project = project.with_new_file(
        "pyproject.toml",
        pyproject.replace("dependencies = []", 'dependencies = ["six"]'),
    )

    changeset = await _generate(project, False)

    assert await changeset.modified_paths() == ["uv.lock"]


@pytest.mark.asyncio
async def test_generate_after_release(dagger_session: dagger.Session) -> None:
    """Test that a new project version does not change the lock file.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    project = await new_project(SDKClient)
    pyproject = await project.file("pyproject.toml").contents()
    # The description is next to the version, so the merge has a conflict.
    released = pyproject.replace('version = "0.0.0"', 'version = "1.0.0"').replace(
        'description = ""', 'description = "Mine"'
    )
    project = project.with_new_file("pyproject.toml", released)

    changeset = await _generate(project, False)

    assert await changeset.modified_paths() == ["uv.lock"]


@pytest.mark.asyncio
async def test_generate_writes_root_commit(dagger_session: dagger.Session) -> None:
    """Test that a repository without commits gets the root commit.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    audit_file = await SDKClient._container_security_audit_file(core().directory())
    container = await container_git(PLATFORM_DEFAULT, audit_file)
    repository = (
        container.with_directory(".", core().directory())
        .with_exec(["git", "init", "--initial-branch", "main"])
        .directory(".")
    )

    project = repository.with_changes(await _generate(repository, False))

    log = (
        await container.with_directory(".", project)
        .with_exec(["git", "log", "--format=%s"])
        .stdout()
    )
    assert log == "chore: initialize empty root commit\n"


@pytest.mark.asyncio
async def test_generate_overwrite(dagger_session: dagger.Session) -> None:
    """Test that overwrite replaces the edited files.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    project = await new_project(SDKClient)
    generated = await project.file("README.md").contents()
    project = project.with_new_file("README.md", "# Mine\n")

    changeset = await _generate(project, True)

    updated = project.with_changes(changeset)
    assert await updated.file("README.md").contents() == generated


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("pyproject", "authors"),
    [
        ("[tool.mine]\n", None),
        ('[project]\nname = "mine"\n', None),
        (
            '[project]\nauthors = [{ name = "Bob \\"B\\"" }]\n',
            [{"name": 'Bob "B"'}],
        ),
    ],
    ids=["no_project_table", "no_authors", "author_without_email"],
)
async def test_generate_existing_pyproject(
    dagger_session: dagger.Session, pyproject: str, authors: list[dict[str, str]] | None
) -> None:
    """Test generate on a project that defines only some of the metadata.

    Args:
        dagger_session: The active Dagger engine session fixture.
        pyproject: Contents of the existing pyproject.toml file.
        authors: Expected authors, or `None` for the default author.
    """
    project = core().directory().with_new_file("pyproject.toml", pyproject)

    updated = project.with_changes(await _generate(project, False))

    metadata = tomllib.loads(await updated.file("pyproject.toml").contents())
    default_author = ProjectAuthor()
    assert metadata["project"]["authors"] == (
        authors or [{"name": default_author.name, "email": default_author.email}]
    )
    tomllib.loads(await updated.file("zensical.toml").contents())


@pytest.mark.asyncio
async def test_generate_keeps_git_identity_unset(
    dagger_session: dagger.Session,
) -> None:
    """Test that a new repository has no user identity configured.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    project = await new_project(SDKClient)

    assert "[user]" not in await project.file(".git/config").contents()
