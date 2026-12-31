"""file module."""

from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Self, final

from dagger_clients.core import File, core

from ..template.renderer import Template


@final
@dataclass(frozen=True, slots=True)
class TargetFile:
    """Immutable file paired with its target output directory.

    Attributes:
        file: File object to be written.
        output_path: Target path for the file.
    """

    file: File
    output_path: str

    @classmethod
    def from_template(cls, template: Template) -> Self:
        """Build an instance from a template.

        Args:
            template: Source template.

        Returns:
            A new instance containing the initialized file and output path.
        """
        output_path_str, contents = template.render()
        file_obj = core().file(
            PurePosixPath(output_path_str).name, contents, permissions=0o644
        )
        return cls(file=file_obj, output_path=output_path_str)
