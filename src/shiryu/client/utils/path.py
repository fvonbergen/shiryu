"""path module."""

from pathlib import PurePosixPath
from typing import Final

SOURCE_CODE_FOLDER: Final = "src"
SOURCE_CODE_PATH: Final = PurePosixPath(SOURCE_CODE_FOLDER)
