"""test_template module."""

from pathlib import Path, PurePosixPath

from shiryu.sdk.python.templates import PYTHON_JINJA_ENVIRONMENT
from shiryu.utils.template import TemplateFile


def test_template_file() -> None:
    """Test the TemplateFile class."""
    file_name = Path("file_name")
    output_directory = PurePosixPath("output_directory")
    template_file = TemplateFile(file_name, output_directory=output_directory)
    assert (
        template_file.file_name == file_name
        and template_file.output_directory == output_directory
        and template_file.output_file_name == file_name
        and template_file.output_path == output_directory / file_name
    )
    output_file_name = PurePosixPath("output_file_name")
    template_file = TemplateFile(
        file_name, output_directory=output_directory, output_file_name=output_file_name
    )
    assert (
        template_file.file_name == file_name
        and template_file.output_directory == output_directory
        and template_file.output_file_name == output_file_name
        and template_file.output_path == output_directory / output_file_name
    )


def test_documenter_audit_agent_system_prompt() -> None:
    """The agent prompt extends the ordinary auditor prompt without changing it."""
    context = {"project_src_path": "src"}
    audit_prompt = PYTHON_JINJA_ENVIRONMENT.get_template(
        "documenter_audit_system_prompt.txt.jinja2"
    ).render(**context)
    agent_prompt = PYTHON_JINJA_ENVIRONMENT.get_template(
        "documenter_audit_agent_system_prompt.txt.jinja2"
    ).render(**context)

    assert agent_prompt == (
        audit_prompt
        + "\n\nCRITICAL: You have a Container tool with the repository source code mounted. "
        "You MUST use `withExec` (e.g., `cat <file>` or `git diff`) on the container tool "
        "to read the actual files before auditing. NEVER guess or invent file contents."
    )
