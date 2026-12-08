"""test_modules_init module."""

from pathlib import Path
from typing import Final

import pytest
from unit._package import TESTS_PACKAGE_PATH
from unit.shiryu.client.modules._module_valid.module import DummySDKClientModule

from shiryu.client.module import SDKClientModule
from shiryu.client.modules import (
    MODULE_FILENAME,
    __get_sdk_client_modules,
    sdk_client_modules,
)

PACKAGE_ROOT: Final = Path(__file__).parent
VALID_MODULES_DIR: Final = PACKAGE_ROOT / "_module_valid"
INVALID_MODULES_DIR: Final = PACKAGE_ROOT / "_module_invalid"


def test_module_filename() -> None:
    """Verify MODULE_FILENAME matches the expected module file name."""
    assert MODULE_FILENAME == "module.py"


def test_get_sdk_client_modules_default() -> None:
    """Verify default discovery matches module-level sdk_client_modules."""
    discovered = __get_sdk_client_modules()

    assert discovered == sdk_client_modules
    assert len(discovered) > 0
    assert all(issubclass(cls, SDKClientModule) for cls in discovered)


def test_get_sdk_client_modules_valid_fixture_dir() -> None:
    """Verify discovery of a valid SDKClientModule subclass in _module_valid."""
    discovered = __get_sdk_client_modules(
        root_directory=VALID_MODULES_DIR, package_path=TESTS_PACKAGE_PATH
    )

    assert discovered == frozenset({DummySDKClientModule})


def test_get_sdk_client_modules_invalid_fixture_dir() -> None:
    """Verify TypeError is raised when _module_invalid defines an invalid sdk_module."""
    with pytest.raises(TypeError, match="Expected 'SDKClientModule' subclass"):
        __get_sdk_client_modules(
            root_directory=INVALID_MODULES_DIR, package_path=TESTS_PACKAGE_PATH
        )
