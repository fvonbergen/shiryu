"""client subpackage."""

import dagger
from dagger_clients.core import Changeset

from ..base.module import (
    OPTIONAL_PROJECT_NAME_DAGGER_DEFAULT,
    OVERWRITE_DAGGER_DEFAULT,
    PLATFORM_DAGGER_DEFAULT,
    SCM_DAGGER_DEFAULT,
    OptionalProjectNameDaggerType,
    OverwriteDaggerType,
    PlatformDaggerType,
    SCMDaggerType,
)
from ..base.utils.dagger.function import add_enum_values_as_methods
from ..base.utils.enum import create_enum
from .module import SDKClientModule, SDKClientModuleInitializerType
from .modules import sdk_client_modules

options_enum = create_enum(
    "SDKClientModuleOptions",
    {sdk_module.__name__.upper(): sdk_module for sdk_module in sdk_client_modules},
    is_unique=True,
)


@add_enum_values_as_methods(options_enum)
class SDKClient(SDKClientModule):
    """SDK client class."""

    @staticmethod
    def _initializer_cls() -> SDKClientModuleInitializerType:
        """Return the combined initializer class.

        Returns:
            Combined initializer class.

        Raises:
            TypeError: If MRO cannot be resolved for the initializer class.
        """
        initializers: list[SDKClientModuleInitializerType] = [
            SDKClientModule._initializer_cls()
        ]
        # Prepend so later modules take precedence in MRO over earlier ones.
        for module_type in sdk_client_modules:
            initializers.insert(0, module_type._initializer_cls())

        return type("SDKClientInitializer", (*initializers,), {})

    @dagger.function(
        doc="Returns a changeset to initialize a project with the SDK module directory."
    )
    @dagger.generate
    async def generate(
        self,
        *,
        project_name: OptionalProjectNameDaggerType = (
            OPTIONAL_PROJECT_NAME_DAGGER_DEFAULT
        ),
        overwrite: OverwriteDaggerType = OVERWRITE_DAGGER_DEFAULT,
        scm: SCMDaggerType = SCM_DAGGER_DEFAULT,
        platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT,
    ) -> Changeset:
        """Returns a changeset to initialize a project with the SDK module directory.

        Args:
            project_name: Project name.
            overwrite: Whether to replace the existing files with the generated ones.
            scm: Project Source Code Management (SCM) list to be targeted or configured.
            platform: The container platform.

        Returns:
            A changeset to initialize a project with the SDK module directory.
        """
        return await self._init(project_name, overwrite, scm, platform)
