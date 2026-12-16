"""test_module_init module."""

import tomllib

import dagger
import pytest
from dagger_clients.core import Directory, Platform, core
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

from shiryu.base.utils.scm.common import SCM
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
async def test_sdk_client_generate_merges_toml_and_is_idempotent(
    dagger_session: dagger.Session,
) -> None:
    """Preserve each tool's custom settings through repeated generation."""
    contents = {
        "pyproject.toml": '[project]\nname = "test-project"\nversion = "1.0.0"\n',
        "uv.toml": '[audit]\nignore = ["GHSA-xxxx-xxxx-xxxx"]\n',
        "ruff.toml": '[lint]\nselect = ["F"] # Custom rules\n',
        "ty.toml": '[src]\ninclude = ["custom"]\n',
        "cchk.toml": "[commit]\nsubject_max_length = 100 # Custom limit\n",
        ".pymarkdown.toml": (
            "[tool.pymarkdown.plugins.MD013]\nline_length = 120 # Custom limit\n"
        ),
        ".cz.toml": '[tool.commitizen]\npre_bump_hooks = ["custom"]\n',
        "zensical.toml": (
            '[project.theme]\nfeatures = ["custom"]\n'
            '[[project.theme.palette]]\nscheme = "custom"\n'
        ),
    }
    source = core().directory()
    for path, content in contents.items():
        source = source.with_new_file(path, content)

    async def generate(directory: Directory) -> Directory:
        changes = await (await SDKClient.create(ws=directory.as_workspace())).generate(
            project_name="test-project",
            override=False,
            scm=[SCM.GITLAB],
            platform=Platform("linux/amd64"),
        )
        return directory.with_changes(changes)

    initialized = await generate(source)
    repeated = await generate(initialized)
    for path in (*contents, "uv.lock"):
        assert (
            await initialized.file(path).contents()
            == await repeated.file(path).contents()
        )

    ruff = await initialized.file("ruff.toml").contents()
    assert "# Custom rules" in ruff
    assert tomllib.loads(ruff)["lint"]["select"] == ["F"]
    markdown = await initialized.file(".pymarkdown.toml").contents()
    assert "# Custom limit" in markdown
    md013 = tomllib.loads(markdown)["tool"]["pymarkdown"]["plugins"]["MD013"]
    assert md013 == {"line_length": 120, "table_line_length": 100}
    ty = tomllib.loads(await initialized.file("ty.toml").contents())
    assert ty["src"]["include"] == ["custom"]
    assert "environment" in ty
    cchk = await initialized.file("cchk.toml").contents()
    assert "# Custom limit" in cchk
    assert tomllib.loads(cchk)["commit"] == {
        "subject_max_length": 100,
        "subject_min_length": 10,
        "body_max_line_length": 72,
    }
    cz = tomllib.loads(await initialized.file(".cz.toml").contents())
    assert cz["tool"]["commitizen"]["pre_bump_hooks"] == ["custom"]
    zensical = tomllib.loads(await initialized.file("zensical.toml").contents())
    assert zensical["project"]["theme"]["features"] == ["custom"]
    assert zensical["project"]["theme"]["palette"] == [{"scheme": "custom"}]
    assert "font" in zensical["project"]["theme"]


@pytest.mark.asyncio
async def test_sdk_client_update_replaces_generated_files(
    dagger_session: dagger.Session,
) -> None:
    """Replace generated files with defaults and preserve unmanaged files."""
    source = (
        core()
        .directory()
        .with_new_file("pyproject.toml", "invalid TOML = [")
        .with_new_file("uv.toml", "invalid TOML = [")
        .with_new_file("uv.lock", "invalid lock")
        .with_new_file("ruff.toml", "invalid TOML = [")
        .with_new_file("ty.toml", "invalid TOML = [")
        .with_new_file("cchk.toml", "invalid TOML = [")
        .with_new_file(".pymarkdown.toml", "invalid TOML = [")
        .with_new_file(".cz.toml", "invalid TOML = [")
        .with_new_file("zensical.toml", "invalid TOML = [")
        .with_new_file("README.md", "custom readme\n")
        .with_new_file("src/test_project/__init__.py", "custom code\n")
        .with_new_file("src/test_project/custom.py", "keep me\n")
        .with_new_file("unmanaged.txt", "keep me\n")
    )

    async def generate(directory: Directory) -> Directory:
        changes = await (await SDKClient.create(ws=directory.as_workspace())).generate(
            project_name="test-project",
            override=True,
            scm=[SCM.GITLAB],
            platform=Platform("linux/amd64"),
        )
        return directory.with_changes(changes)

    initialized = await generate(source)
    defaults = await generate(core().directory())
    repeated = await generate(initialized)
    for path in (
        "pyproject.toml",
        "uv.toml",
        "uv.lock",
        "ruff.toml",
        "ty.toml",
        "cchk.toml",
        ".pymarkdown.toml",
        ".cz.toml",
        "zensical.toml",
        "README.md",
        "src/test_project/__init__.py",
    ):
        expected = await defaults.file(path).contents()
        assert await initialized.file(path).contents() == expected
        assert await repeated.file(path).contents() == expected

    assert (
        await initialized.file("src/test_project/custom.py").contents() == "keep me\n"
    )
    assert await initialized.file("unmanaged.txt").contents() == "keep me\n"
    project = tomllib.loads(await initialized.file("pyproject.toml").contents())
    assert project["project"]["name"] == "test-project"
    assert project["project"]["version"] == "0.0.0"
    assert project["project"]["dependencies"] == []
    assert tomllib.loads(await initialized.file("cchk.toml").contents()) == {
        "commit": {
            "subject_max_length": 72,
            "subject_min_length": 10,
            "body_max_line_length": 72,
        }
    }
    lock = tomllib.loads(await initialized.file("uv.lock").contents())
    assert any(package["name"] == "test-project" for package in lock["package"])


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
        override=inputs.override,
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
        override=inputs.override,
        scm=inputs.scm,
        platform=inputs.platform,
    )

    added_paths = await second_changeset.added_paths()
    if inputs.override:
        assert added_paths == []
        result = modified_workspace.with_changes(second_changeset)
        project = tomllib.loads(
            await result.directory("/").file("pyproject.toml").contents()
        )
        assert project["project"]["name"] == inputs.project_name
        assert project["project"]["version"] == "0.0.0"
    else:
        assert added_paths == [
            f"src/{package_name_canonical}/",
            f"src/{package_name_canonical}/__init__.py",
            f"src/{package_name_canonical}/py.typed",
        ]
