"""test_tester module."""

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
from shiryu.base.utils.dagger.client import WORKDIR_PATH
from shiryu.base.utils.dagger.function import ProjectNameType
from shiryu.base.utils.scm.common import SCM
from shiryu.client.modules.tester.module import (
    Tester as _Tester,
)  # Avoid pytest Test* collection warning


# Avoid pytest test_* collection warning
def _tester_init_paths(project_name: ProjectNameType, scm: SCMType) -> Paths:
    """Get tester initializer paths.

    Args:
        project_name: Project name.
        scm: Project Source Code Management (SCM) list to be targeted or configured.

    Returns:
        The tester initializer paths.
    """
    return (
        *(".coveragerc",),
        *((".gitlab/jobs/.tester_unit_report.yml",) if SCM.GITLAB in scm else ()),
        *(
            (
                ".github/actions/",
                ".github/actions/tester_unit_report/",
                ".github/actions/tester_unit_report/action.yml",
            )
            if SCM.GITHUB in scm
            else ()
        ),
        *("pytest.unit.ini", "tests/", "tests/unit/"),
    )


TEST_CASES = build_test_cases_init((_tester_init_paths,))


@pytest.mark.asyncio
@pytest.mark.parametrize("test_case", TEST_CASES, ids=lambda test_case: test_case.name)
async def test_tester_init(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Test tester init function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    inputs = test_case.inputs

    init_changeset = await (await _Tester.create(ws=inputs.workspace))._init(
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
async def test_tester_unit_report_without_keyword(
    dagger_session: dagger.Session,
) -> None:
    """Test tester unit report function module without keyword.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    is_update = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await _Tester.create(ws=source.as_workspace()))._init(
        project_name=project_name, is_update=is_update, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    stdout = await (await _Tester.create(ws=init_source.as_workspace())).unit_report(
        platform=platform
    )
    stdout_regex = re.compile(
        r"^={29} test session starts ={30}\n"
        r"platform linux -- Python (?P<python_major_version>\d+)\.\d+\.\d+, pytest-\d+\.\d+\.\d+, pluggy-\d+\.\d+\.\d+ -- /opt/.venv/bin/python\n"  # noqa: E501
        r"cachedir: \.pytest_cache\n"
        rf"rootdir: {WORKDIR_PATH}\n"
        r"configfile: pytest\.unit\.ini\n"
        r"testpaths: tests/unit\n"
        # r"plugins: asyncio-\d+\.\d+\.\d+, cov-\d+\.\d+\.\d+, xdist-\d+\.\d+\.\d+\n"
        r"plugins: .*\n"  # plugins order might vary between python versions.
        r"asyncio: mode=Mode\.STRICT, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function\n"  # noqa: E501
        r"created: (?P<worker>(?P<is_singular>1)|[2-9]|\d{2,})/(?P=worker) worker(?(is_singular)|s)\n"  # noqa: E501
        r"(?P=worker) worker(?(is_singular)|s) \[0 items\]\n"
        r"\n"
        r"scheduling tests via LoadScheduling\n"
        r"\n"
        r"={32} tests coverage ={32}\n"
        r"_{15} coverage: platform linux, python (?P=python_major_version)\.\d+\.\d+-final-\d+ _{16}\n"  # noqa: E501
        r"\n"
        r"Name                              Stmts   Miss  Cover   Missing\n"
        r"---------------------------------------------------------------\n"
        r"src/no_project_name/__init__\.py       0      0   100%\n"
        r"---------------------------------------------------------------\n"
        r"TOTAL                                 0      0   100%\n"
        r"Coverage XML written to file coverage\.xml\n"
        r"Required test coverage of 90\.0% reached\. Total coverage: 100\.00%\n"
        r"={28} no tests ran in \d+\.\d{2}s ={29}\n$",
        re.DOTALL,
    )

    assert stdout_regex.match(stdout)


@pytest.mark.asyncio
async def test_tester_unit_report_with_keyword(dagger_session: dagger.Session) -> None:
    """Test tester unit report function module with keyword.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    is_update = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await _Tester.create(ws=source.as_workspace()))._init(
        project_name=project_name, is_update=is_update, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    stdout = await (await _Tester.create(ws=init_source.as_workspace())).unit_report(
        keyword="__init__", platform=platform
    )
    stdout_regex = re.compile(
        r"^={29} test session starts ={30}\n"
        r"platform linux -- Python (?P<python_major_version>\d+)\.\d+\.\d+, pytest-\d+\.\d+\.\d+, pluggy-\d+\.\d+\.\d+ -- /opt/.venv/bin/python\n"  # noqa: E501
        r"cachedir: \.pytest_cache\n"
        rf"rootdir: {WORKDIR_PATH}\n"
        r"configfile: pytest\.unit\.ini\n"
        r"testpaths: tests/unit\n"
        # r"plugins: asyncio-\d+\.\d+\.\d+, cov-\d+\.\d+\.\d+, xdist-\d+\.\d+\.\d+\n"
        r"plugins: .*\n"  # plugins order might vary between python versions.
        r"asyncio: mode=Mode\.STRICT, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function\n"  # noqa: E501
        r"created: (?P<worker>(?P<is_singular>1)|[2-9]|\d{2,})/(?P=worker) worker(?(is_singular)|s)\n"  # noqa: E501
        r"(?P=worker) worker(?(is_singular)|s) \[0 items\]\n"
        r"\n"
        r"scheduling tests via LoadScheduling\n"
        r"\n"
        r"={32} tests coverage ={32}\n"
        r"_{15} coverage: platform linux, python (?P=python_major_version)\.\d+\.\d+-final-\d+ _{16}\n"  # noqa: E501
        r"\n"
        r"Name                              Stmts   Miss  Cover   Missing\n"
        r"---------------------------------------------------------------\n"
        r"src/no_project_name/__init__\.py       0      0   100%\n"
        r"---------------------------------------------------------------\n"
        r"TOTAL                                 0      0   100%\n"
        r"Coverage XML written to file coverage\.xml\n"
        r"={28} no tests ran in \d+\.\d{2}s ={29}\n$",
        re.DOTALL,
    )

    assert stdout_regex.match(stdout)


@pytest.mark.asyncio
async def test_tester_unit_without_keyword(
    dagger_session: dagger.Session,
) -> None:
    """Test tester unit function module without keyword.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    is_update = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await _Tester.create(ws=source.as_workspace()))._init(
        project_name=project_name, is_update=is_update, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    await (await _Tester.create(ws=init_source.as_workspace())).unit(platform=platform)


@pytest.mark.asyncio
async def test_tester_unit_with_keyword(dagger_session: dagger.Session) -> None:
    """Test tester unit function module with keyword.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    source = core().directory()
    project_name = PROJECT_NAME_DEFAULT
    is_update = False
    scm = [SCM.GITHUB, SCM.GITLAB]
    platform = Platform("linux/amd64")

    init_changeset = await (await _Tester.create(ws=source.as_workspace()))._init(
        project_name=project_name, is_update=is_update, scm=scm, platform=platform
    )
    init_source = source.with_changes(init_changeset)
    await (await _Tester.create(ws=init_source.as_workspace())).unit(
        keyword="__init__", platform=platform
    )
