"""test_file module."""

from pathlib import Path, PurePosixPath
from typing import Final

import dagger
import pytest

from shiryu.base.utils.dagger.file import TargetFile
from shiryu.base.utils.template.renderer import Template, TemplateFile

TEMPLATES_PATH: Final = Path(__file__).parent / "_template_data"


@pytest.mark.asyncio
async def test_target_file_from_template(dagger_session: dagger.Session) -> None:
    """Verify TargetFile.from_template builds a Dagger File and preserves output_path.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    template_file = TemplateFile(
        file_path=Path("dummy"), output_directory=PurePosixPath("sub")
    )
    template = Template(
        TEMPLATES_PATH, template_file=template_file, mapping={"name": "dummy"}
    )
    output_path, contents = template.render()

    target = TargetFile.from_template(template)

    assert isinstance(target, TargetFile)
    assert target.output_path == output_path == "sub/dummy"
    assert await target.file.contents() == contents
