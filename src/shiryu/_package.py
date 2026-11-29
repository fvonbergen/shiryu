"""_package module."""

from pathlib import Path
from typing import Final

SDK_PACKAGE_PATH: Final = Path(__file__).parent
SDK_PACKAGE_NAME: Final = SDK_PACKAGE_PATH.stem
