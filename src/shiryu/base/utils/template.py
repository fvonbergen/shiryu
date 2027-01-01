"""template module."""

from collections.abc import Iterable, Mapping, Set
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Final, final

import jinja2
from packaging.version import Version

from ..._package import SDK_PACKAGE_NAME, SDK_PACKAGE_PATH

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

PACKAGE_TEMPLATES_PATH: Final = Path("templates")
TEMPLATE_FILE_SUFFIX: Final = "jinja2"


def _toml_escape(value: str) -> str:
    """Escape a value to be written inside a TOML basic string.

    Args:
        value: The value to escape.

    Returns:
        The escaped value.
    """
    return value.replace("\\", "\\\\").replace('"', '\\"')


def get_jinja_environment(
    file_path: Path,
    *,
    package_name: str = SDK_PACKAGE_NAME,
    package_path: Path = SDK_PACKAGE_PATH,
) -> jinja2.Environment:
    """Get jinja environment based on current file path.

    Args:
        file_path: Current file path.
        package_name: Import name of the package that contains the template directory.
        package_path: Directory within the imported package that contains the templates.

    Returns:
        A jinja environment positioned on the current file path.

    Raises:
        NotADirectoryError: If the parent directory of file_path does not exist or is
            not a directory.
        ValueError: If templates_file_path is not located within package_path.
        jinja2.TemplateError: If Jinja fail to initialize the environment or
            PackageLoader.
    """
    templates_file_path = file_path.parent
    if not templates_file_path.is_dir():
        msg = f"Inexistent templates file path: {templates_file_path}"
        raise NotADirectoryError(msg)
    # The templates are not HTML, so nothing is autoescaped.
    environment = jinja2.Environment(  # noqa: S701
        loader=jinja2.PackageLoader(
            package_name,
            package_path=str(templates_file_path.relative_to(package_path)),
        ),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        undefined=jinja2.StrictUndefined,
    )
    environment.filters["toml_escape"] = _toml_escape
    return environment


@final
@dataclass(frozen=True, slots=True)
class TemplateFile:
    """TemplateFile class."""

    file_path: Path
    output_directory: PurePosixPath = field(default_factory=PurePosixPath, kw_only=True)
    output_file_name: PurePosixPath = field(default_factory=PurePosixPath, kw_only=True)

    def __post_init__(self) -> None:
        """Normalize default output paths."""
        if self.output_file_name == PurePosixPath():
            object.__setattr__(
                self, "output_file_name", PurePosixPath(self.file_path.name)
            )

    @property
    def output_path(self) -> PurePosixPath:
        """Get output path.

        Returns:
            Output path.
        """
        return self.output_directory / self.output_file_name


type TemplateScalar = str | int | float | bool | DataclassInstance | Version | None
type TemplateHashable = (
    TemplateScalar | tuple[TemplateHashable, ...] | frozenset[TemplateHashable]
)
type TemplateValue = (
    TemplateHashable
    | Set[TemplateHashable]
    | Iterable[TemplateValue]
    | Mapping[str, TemplateValue]
)
type TemplateMapping = Mapping[str, TemplateValue]


@final
@dataclass(frozen=True, slots=True)
class Template:
    """Template class."""

    jinja_environment: jinja2.Environment = field(repr=False)
    template_file: TemplateFile
    mapping: TemplateMapping = field(default_factory=dict, hash=False)

    @property
    def contents(self) -> str:
        """Get file contents.

        Returns:
            File contents.
        """
        jinja_template = self.jinja_environment.get_template(
            f"{self.template_file.file_path}.{TEMPLATE_FILE_SUFFIX}"
        )
        return jinja_template.render(**self.mapping)
