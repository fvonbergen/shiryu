"""test_documenter module."""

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

from shiryu.base.module import SCMType
from shiryu.base.utils.dagger.client import container_debian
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
        The documenter initializer paths.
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
    actual, expected = await init_paths(Documenter, test_case)

    assert actual == expected


@pytest.mark.asyncio
async def test_documenter_document_without_keyword(
    dagger_session: dagger.Session,
) -> None:
    """Test documenter document function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = await new_project(Documenter)
    site_directory = await (
        await Documenter.create(ws=init_source.as_workspace())
    ).build(platform=PLATFORM_DEFAULT)
    package_name_canonical = get_package_name_canonical(PROJECT_NAME_DEFAULT)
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

    for entry, pattern in zip(
        await site_directory.glob("**/*"), expected_changeset_patterns, strict=True
    ):
        assert re.compile(pattern).fullmatch(entry), (
            f"Failed matching '{entry}' against '{pattern}'"
        )


@pytest.mark.asyncio
async def test_documenter_test_failure(dagger_session: dagger.Session) -> None:
    """Test that documentation that does not build fails the check.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = (await new_project(Documenter)).with_new_file(
        "zensical.toml", "[broken\n"
    )
    documenter = await Documenter.create(ws=init_source.as_workspace())

    with pytest.raises(dagger.QueryError):
        await documenter.test(platform=PLATFORM_DEFAULT)


@pytest.mark.asyncio
async def test_documenter_serve(dagger_session: dagger.Session) -> None:
    """Test that the service serves the documentation.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = await new_project(Documenter)
    documenter = await Documenter.create(ws=init_source.as_workspace())
    service = await documenter.serve(platform=PLATFORM_DEFAULT)
    audit_file = await Documenter._container_security_audit_file(init_source)
    container = await container_debian(
        PLATFORM_DEFAULT, audit_file, apt_packages=frozenset({"curl"})
    )
    package_name_canonical = get_package_name_canonical(PROJECT_NAME_DEFAULT)
    url = f"http://docs:8000/reference/api-reference/{package_name_canonical}/"

    retry = ["--retry", "30", "--retry-all-errors", "--retry-delay", "1"]

    page = await (
        container.with_service_binding("docs", service)
        .with_exec(["curl", "--fail", "-H", "Host: localhost:8000", *retry, url])
        .stdout()
    )

    assert str(package_name_canonical) in page
