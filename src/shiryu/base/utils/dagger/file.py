"""file module."""

from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import final

from dagger_clients.core import File


@final
@dataclass(frozen=True, slots=True)
class TargetFile:
    """Immutable file paired with its target output directory.

    Attributes:
        file: File object to be written.
        output_directory: Target directory path for the file.
    """

    file: File
    output_path: PurePosixPath
