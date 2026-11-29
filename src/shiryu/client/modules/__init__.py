"""modules subpackage."""

from importlib import import_module
from pathlib import Path
from typing import Final

from ..._package import SDK_PACKAGE_PATH
from ...base.utils.module import path_to_module_str
from ..module import SDKClientModule

MODULE_FILENAME: Final = "module.py"

type SDKClientModuleType = type[SDKClientModule]
type SDKClientModules = frozenset[SDKClientModuleType]


def __get_sdk_client_modules(
    *,
    root_directory: Path = Path(__file__).parent,
    package_path: Path = SDK_PACKAGE_PATH,
) -> SDKClientModules:
    """
    Discover and return all SDKClientModule subclasses from nested `module.py` files.

    Args:
        root_directory: Directory to scan recursively for `module.py` files.
        package_path: Package directory path used to derive the parent import root.

    Returns:
        Discovered `SDKClientModule` subclasses.

    Raises:
        TypeError: If an imported module's `sdk_module` is missing or not a subclass.
    """
    package = path_to_module_str(
        root_directory.relative_to(package_path.parent), is_package=False
    )
    modules: set[SDKClientModuleType] = set()
    for path in sorted(root_directory.rglob(MODULE_FILENAME)):
        relative_module = path_to_module_str(path.relative_to(root_directory))
        import_name = (
            relative_module
            if relative_module.startswith(".")
            else f".{relative_module}"
        )
        imported = import_module(import_name, package=package)

        sdk_module = getattr(imported, "sdk_module", None)
        if not (
            isinstance(sdk_module, type) and issubclass(sdk_module, SDKClientModule)
        ):
            msg = (
                f"Expected '{SDKClientModule.__qualname__}' subclass in "
                f"'{imported.__name__}.sdk_module', got {type(sdk_module).__name__}."
            )
            raise TypeError(msg)

        modules.add(sdk_module)

    return frozenset(modules)


sdk_client_modules: Final = __get_sdk_client_modules()
