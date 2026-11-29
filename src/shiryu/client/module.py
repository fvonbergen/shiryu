"""module module."""

from ..base.context import SDKModuleInitContextContainer, SDKModuleInitContextDirectory
from ..base.module import SDKModule, SDKModuleInitializer


class SDKClientModuleInitializer(SDKModuleInitializer[SDKModuleInitContextDirectory]):
    """SDKClientModuleInitializer class."""

    @classmethod
    def _create_init_context_directory(cls) -> SDKModuleInitContextDirectory:
        """Create an initialization context.

        Returns:
            An initialization context.
        """
        return SDKModuleInitContextDirectory()


type SDKClientModuleInitializerType = type[SDKClientModuleInitializer]


class SDKClientModule(
    SDKModule[SDKClientModuleInitializerType, SDKModuleInitContextContainer]
):
    """SDKClientModule class."""

    @staticmethod
    def _initializer_cls() -> SDKClientModuleInitializerType:
        """Initializer class.

        Returns:
            The initializer class.
        """
        return SDKClientModuleInitializer

    @classmethod
    def _create_init_context_container(cls) -> SDKModuleInitContextContainer:
        """Create an initialization context container.

        Returns:
            An initialization context container.
        """
        return SDKModuleInitContextContainer()
