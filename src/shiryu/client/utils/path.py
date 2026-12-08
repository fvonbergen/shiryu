"""path module."""

from pathlib import PurePosixPath
from typing import Final

DOCUMENTATION_FOLDER: Final = "docs"
DOCUMENTATION_PATH: Final = PurePosixPath(DOCUMENTATION_FOLDER)
SOURCE_CODE_FOLDER: Final = "src"
SOURCE_CODE_PATH: Final = PurePosixPath(SOURCE_CODE_FOLDER)
TESTS_FOLDER: Final = "tests"
TESTS_UNIT_FOLDER: Final = "unit"
TESTS_UNIT_PATH: Final = PurePosixPath(TESTS_FOLDER) / TESTS_UNIT_FOLDER
