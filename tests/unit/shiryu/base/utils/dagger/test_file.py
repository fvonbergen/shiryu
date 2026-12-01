"""test_file module."""

from pathlib import Path, PurePosixPath
from typing import Final

import dagger
import pytest

from shiryu.base.utils.dagger.file import TargetFile
from shiryu.base.utils.template import Template, TemplateFile, get_jinja_environment

PACKAGE_ROOT: Final = Path(__file__).parent
TEMPLATE_FILE_NAME: Final = "dummy.jinja2"
TEMPLATE_FILE: Final = PACKAGE_ROOT / "_template_data" / TEMPLATE_FILE_NAME
TEST_PACKAGE_NAME: Final = "tests.unit.shiryu.base.utils"


@pytest.mark.asyncio
async def test_target_file_from_template(dagger_session: dagger.Session) -> None:
    """Verify TargetFile.from_template builds a Dagger File and preserves output_path.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    env = get_jinja_environment(
        TEMPLATE_FILE, package_name=TEST_PACKAGE_NAME, package_path=PACKAGE_ROOT
    )

    template_file_stem = PurePosixPath(TEMPLATE_FILE_NAME).stem
    output_template_file_path = PurePosixPath(template_file_stem)
    template_file = TemplateFile(file_path=Path(template_file_stem))
    mapping = {"name": "dummy"}
    template = Template(
        jinja_environment=env, template_file=template_file, mapping=mapping
    )

    target = TargetFile.from_template(template)

    assert isinstance(target, TargetFile)
    assert target.output_path == output_template_file_path
    assert await target.file.contents() == template.contents
