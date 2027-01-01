"""test_tester module."""

import re

import dagger
import pytest
from unit.shiryu.client.modules.common import PLATFORM_DEFAULT, Paths, new_project
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    init_paths,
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
    actual, expected = await init_paths(_Tester, test_case)

    assert actual == expected


@pytest.mark.asyncio
async def test_tester_unit_report_without_keyword(
    dagger_session: dagger.Session,
) -> None:
    """Test tester unit report function module without keyword.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = await new_project(_Tester)
    stdout = await (await _Tester.create(ws=init_source.as_workspace())).unit_report(
        platform=PLATFORM_DEFAULT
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
    init_source = await new_project(_Tester)
    stdout = await (await _Tester.create(ws=init_source.as_workspace())).unit_report(
        keyword="__init__", platform=PLATFORM_DEFAULT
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
    init_source = await new_project(_Tester)
    await (await _Tester.create(ws=init_source.as_workspace())).unit(
        platform=PLATFORM_DEFAULT
    )


@pytest.mark.asyncio
async def test_tester_unit_with_keyword(dagger_session: dagger.Session) -> None:
    """Test tester unit function module with keyword.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = await new_project(_Tester)
    await (await _Tester.create(ws=init_source.as_workspace())).unit(
        keyword="__init__", platform=PLATFORM_DEFAULT
    )


@pytest.mark.asyncio
async def test_tester_unit_without_tests_folder(dagger_session: dagger.Session) -> None:
    """Test that unit passes without tests folder, as in a fresh clone.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    project = (await new_project(_Tester)).without_directory("tests")

    result = await (await _Tester.create(ws=project.as_workspace())).unit(
        platform=PLATFORM_DEFAULT
    )

    assert result is not None


@pytest.mark.asyncio
async def test_tester_unit_failures(dagger_session: dagger.Session) -> None:
    """Test that unit fails on a failing test.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    project = (await new_project(_Tester)).with_new_file(
        "tests/unit/test_broken.py", "def test_broken() -> None:\n    assert False\n"
    )
    tester = await _Tester.create(ws=project.as_workspace())

    with pytest.raises(dagger.ExecError):
        await tester.unit(platform=PLATFORM_DEFAULT)
