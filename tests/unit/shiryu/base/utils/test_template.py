"""test_template module."""

from pathlib import Path, PurePosixPath
from typing import Final

import jinja2
import pytest
from unit._package import TESTS_PACKAGE_PATH

from shiryu.base.utils.template import Template, TemplateFile, get_jinja_environment

PACKAGE_ROOT: Final = Path(__file__).parent
TEMPLATE_FILE_NAME: Final = "dummy.jinja2"
TEMPLATE_FILE: Final = PACKAGE_ROOT / "_template_data" / TEMPLATE_FILE_NAME
TEST_PACKAGE_NAME: Final = ".".join(
    PACKAGE_ROOT.relative_to(TESTS_PACKAGE_PATH.parent).parts
)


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


def test_get_jinja_environment_load_template() -> None:
    """Test the get_jinja_environment function loading a template."""
    env = get_jinja_environment(
        TEMPLATE_FILE, package_name=TEST_PACKAGE_NAME, package_path=PACKAGE_ROOT
    )

    assert isinstance(env, jinja2.Environment)
    assert env.trim_blocks is True
    assert env.lstrip_blocks is True
    assert env.keep_trailing_newline is True
    assert env.undefined is jinja2.StrictUndefined

    template = env.get_template(TEMPLATE_FILE_NAME)

    assert template.render(name="dummy") == "hello dummy!\n"


def test_get_jinja_environment_missing_dir() -> None:
    """Test the get_jinja_environment function with a file in a missing directory."""
    missing_file = PACKAGE_ROOT / "_non_existent_dir" / TEMPLATE_FILE_NAME

    with pytest.raises(NotADirectoryError, match="Inexistent templates file path"):
        get_jinja_environment(
            missing_file, package_name=TEST_PACKAGE_NAME, package_path=PACKAGE_ROOT
        )


def test_get_jinja_environment_outside_package_path() -> None:
    """Test the get_jinja_environment function for an invalid package path."""
    invalid_package_path = "other_root"
    msg = (
        "'/workspace/tests/unit/shiryu/base/utils/_template_data' is not in the subpath"
        f" of '/workspace/tests/unit/shiryu/base/utils/{invalid_package_path}'"
    )
    with pytest.raises(ValueError, match=msg):
        get_jinja_environment(
            TEMPLATE_FILE,
            package_name=TEST_PACKAGE_NAME,
            package_path=PACKAGE_ROOT / invalid_package_path,
        )


def test_template() -> None:
    """Test the Template class."""
    env = get_jinja_environment(
        TEMPLATE_FILE, package_name=TEST_PACKAGE_NAME, package_path=PACKAGE_ROOT
    )
    template_file = TemplateFile(Path(PurePosixPath(TEMPLATE_FILE_NAME).stem))
    mapping = {"name": "dummy"}
    template = Template(
        jinja_environment=env, template_file=template_file, mapping=mapping
    )

    assert template.jinja_environment is env
    assert template.template_file is template_file
    assert template.mapping == mapping
    assert template.contents == "hello dummy!\n"
