"""test_directory module."""

from pathlib import Path, PurePosixPath
from typing import Final

import dagger
import pytest
from dagger_clients.core import core
from unit._package import TESTS_PACKAGE_PATH

from shiryu.base.utils.dagger.directory import directory_with_new_file
from shiryu.base.utils.template import Template, TemplateFile, get_jinja_environment

PACKAGE_ROOT: Final = Path(__file__).parent
TEMPLATE_FILE_NAME: Final = "dummy.jinja2"
TEMPLATE_FILE: Final = PACKAGE_ROOT / "_template_data" / TEMPLATE_FILE_NAME
TEST_PACKAGE_NAME: Final = ".".join(
    PACKAGE_ROOT.relative_to(TESTS_PACKAGE_PATH.parent).parts
)


@pytest.mark.asyncio
async def test_directory_with_new_file(dagger_session: dagger.Session) -> None:
    """Verify directory_with_new_file writes the template to the expected path.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    env = get_jinja_environment(
        TEMPLATE_FILE, package_name=TEST_PACKAGE_NAME, package_path=PACKAGE_ROOT
    )

    template_file_stem = PurePosixPath(TEMPLATE_FILE_NAME).stem
    template_file = TemplateFile(file_path=Path(template_file_stem))
    mapping = {"name": "dummy"}
    template = Template(
        jinja_environment=env, template_file=template_file, mapping=mapping
    )

    base_dir = core().directory()
    updated_dir = directory_with_new_file(base_dir, template)

    entries = await updated_dir.entries()
    assert entries == [template_file_stem]

    file_contents = await updated_dir.file(template_file_stem).contents()
    assert file_contents == "hello dummy!\n"
