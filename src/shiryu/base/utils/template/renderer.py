"""template module."""

import shutil
import string
from collections.abc import Iterable, Mapping, Set
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING, Final, final

import copier
from packaging.version import Version

from .templates import TEMPLATE_TEMPLATES_PATH

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

TEMPLATE_FILE_SUFFIX: Final = "jinja2"
COPIER_SETTINGS_FILE: Final = "copier.yml"
COPIER_SETTINGS_TEMPLATE_PATH: Final = (
    TEMPLATE_TEMPLATES_PATH / f"{COPIER_SETTINGS_FILE}.template"
)
COPIER_SETTINGS_MAPPING: Final = {"templates_suffix": f".{TEMPLATE_FILE_SUFFIX}"}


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

    templates_path: Path
    template_file: TemplateFile
    mapping: TemplateMapping = field(hash=False)

    def render(self) -> tuple[str, str]:
        """
        Render template file and return its output path and contents.

        Returns:
            The output file path and contents.

        Raises:
            FileNotFoundError: If the template, the Copier settings or the rendered
                file does not exist.
        """
        template_file = self.template_file
        template_path = (
            self.templates_path / f"{template_file.file_path}.{TEMPLATE_FILE_SUFFIX}"
        )
        settings = string.Template(
            COPIER_SETTINGS_TEMPLATE_PATH.read_text("utf-8")
        ).substitute(COPIER_SETTINGS_MAPPING)
        with TemporaryDirectory() as tmp_src, TemporaryDirectory() as tmp_dst:
            # Copier renders a whole directory, so stage only what is needed.
            Path(tmp_src, COPIER_SETTINGS_FILE).write_text(settings, encoding="utf-8")
            output_file_name = "file"
            shutil.copyfile(
                template_path,
                Path(tmp_src, f"{output_file_name}.{TEMPLATE_FILE_SUFFIX}"),
            )
            copier.run_copy(
                tmp_src, tmp_dst, data=dict(self.mapping), defaults=True, quiet=True
            )
            contents = Path(tmp_dst, output_file_name).read_text("utf-8")
        return str(template_file.output_path), contents
