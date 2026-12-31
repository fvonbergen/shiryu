"""test_template module."""

from pathlib import Path, PurePosixPath
from typing import Final

import pytest

from shiryu.base.utils.template.renderer import Template, TemplateFile

TEMPLATES_PATH: Final = Path(__file__).parent / "_template_data"


def test_template_file() -> None:
    """Test the TemplateFile class."""
    file_path = Path("file_name")
    output_directory = PurePosixPath("output_directory")
    template_file = TemplateFile(file_path, output_directory=output_directory)

    assert template_file.file_path == file_path
    assert template_file.output_directory == output_directory
    assert template_file.output_file_name == file_path
    assert template_file.output_path == output_directory / file_path

    output_file_name = PurePosixPath("output_file_name")
    template_file = TemplateFile(
        file_path, output_directory=output_directory, output_file_name=output_file_name
    )

    assert template_file.file_path == file_path
    assert template_file.output_directory == output_directory
    assert template_file.output_file_name == output_file_name
    assert template_file.output_path == output_directory / output_file_name


def test_template() -> None:
    """Test the Template class."""
    template_file = TemplateFile(Path("dummy"))
    mapping = {"name": "dummy"}
    template = Template(TEMPLATES_PATH, template_file=template_file, mapping=mapping)

    assert template.templates_path is TEMPLATES_PATH
    assert template.template_file is template_file
    assert template.mapping == mapping
    assert template.render() == ("dummy", "hello dummy!\n")


def test_template_render_output_path() -> None:
    """Test rendering to a custom output directory and file name."""
    template_file = TemplateFile(
        Path("dummy"),
        output_directory=PurePosixPath("output_directory"),
        output_file_name=PurePosixPath("output_file_name"),
    )
    template = Template(TEMPLATES_PATH, template_file, {"name": "dummy"})

    assert template.render() == ("output_directory/output_file_name", "hello dummy!\n")


def test_template_render_missing_variable() -> None:
    """Test rendering fails when the mapping misses a template variable."""
    template = Template(TEMPLATES_PATH, TemplateFile(Path("dummy")), {})

    with pytest.raises(Exception, match="'name' is undefined"):
        template.render()
