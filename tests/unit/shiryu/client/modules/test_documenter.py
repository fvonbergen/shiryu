"""test_documenter module."""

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

from shiryu.base.module import SCMType
from shiryu.base.utils.dagger.function import ProjectNameType
from shiryu.base.utils.scm.common import SCM
from shiryu.client.modules.documenter.module import Documenter
from shiryu.client.utils.python import get_package_name_canonical


def documenter_init_paths(project_name: ProjectNameType, scm: SCMType) -> Paths:
    """Get documenter initializer paths.

    Args:
        project_name: Project name.
        scm: Project Source Code Management (SCM) list to be targeted or configured.

    Returns:
        The tester initializer paths.
    """
    return (
        *(
            (
                ".github/actions/",
                ".github/actions/documenter_build/",
                ".github/actions/documenter_build/action.yml",
                ".github/actions/documenter_test/",
                ".github/actions/documenter_test/action.yml",
            )
            if SCM.GITHUB in scm
            else ()
        ),
        *(
            (
                ".gitlab/jobs/.documenter_build.yml",
                ".gitlab/jobs/.documenter_test.yml",
            )
            if SCM.GITLAB in scm
            else ()
        ),
        *(
            "docs/",
            "docs/explanation/",
            "docs/explanation/index.md",
            "docs/how-to-guides/",
            "docs/how-to-guides/index.md",
            "docs/reference/",
            "docs/reference/api-reference/",
            "docs/reference/api-reference/index.md",
            "docs/reference/index.md",
            "docs/tutorials/",
            "docs/tutorials/index.md",
            "docs/index.md",
            "zensical.toml",
        ),
    )


TEST_CASES = build_test_cases_init((documenter_init_paths,))


@pytest.mark.asyncio
@pytest.mark.parametrize("test_case", TEST_CASES, ids=lambda test_case: test_case.name)
async def test_documenter_init(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Test documenter init function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    inputs = test_case.inputs

    init_changeset = await (await Documenter.create(ws=inputs.workspace))._init(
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
async def test_documenter_document_without_keyword(
    dagger_session: dagger.Session,
) -> None:
    """Test documenter document function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    override = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await Documenter.create(ws=source.as_workspace()))._init(
        project_name=project_name, override=override, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    site_directory = await (
        await Documenter.create(ws=init_source.as_workspace())
    ).build(platform=platform)
    package_name_canonical = get_package_name_canonical(project_name)
    expected_changeset_patterns = (
        r"^404\.html$",
        r"^assets/$",
        r"^assets/images/$",
        r"^assets/images/favicon\.png$",
        r"^assets/javascripts/$",
        r"^assets/javascripts/LICENSE$",
        r"^assets/javascripts/bundle\.[a-f0-9]{8}\.min\.js$",
        r"^assets/javascripts/git-revision-date-localized\.[a-f0-9]{8}\.min\.js$",
        r"^assets/javascripts/workers/$",
        r"^assets/javascripts/workers/search\.[a-f0-9]{8}\.min\.js$",
        r"^assets/stylesheets/$",
        r"^assets/stylesheets/classic/$",
        r"^assets/stylesheets/classic/main\.[a-f0-9]{8}\.min\.css$",
        r"^assets/stylesheets/classic/palette\.[a-f0-9]{8}\.min\.css$",
        r"assets/stylesheets/git-revision-date-localized\.[a-f0-9]{8}\.min\.css",
        r"^assets/stylesheets/modern/$",
        r"^assets/stylesheets/modern/main\.[a-f0-9]{8}\.min\.css$",
        r"^assets/stylesheets/modern/palette\.[a-f0-9]{8}\.min\.css$",
        r"^explanation/$",
        r"^explanation/index\.html$",
        r"^how-to-guides/$",
        r"^how-to-guides/index\.html$",
        r"^index\.html$",
        r"^objects\.inv$",
        r"^reference/$",
        r"^reference/api-reference/$",
        r"^reference/api-reference/index\.html$",
        rf"^reference/api-reference/{package_name_canonical}/$",
        rf"^reference/api-reference/{package_name_canonical}/index\.html$",
        r"^reference/index\.html$",
        r"^search\.json$",
        r"^sitemap\.xml$",
        r"^tutorials/$",
        r"^tutorials/index\.html$",
    )

    # NOTE: this is because SUMMARY is added in the feat/add-documentation branch
    #  After merge documentation, the SUMMARY files will be included in the site entries
    #  and these lines can be removed.
    site_entries = await site_directory.glob("**/*")
    site_entries_without_summaries = (
        entry
        for entry in site_entries
        if re.search(r"(?:^|/)SUMMARY(?:/|$)", entry) is None
    )
    for entry, pattern in zip(
        site_entries_without_summaries, expected_changeset_patterns, strict=True
    ):
        assert re.compile(pattern).fullmatch(entry), (
            f"Failed matching '{entry}' against '{pattern}'"
        )
