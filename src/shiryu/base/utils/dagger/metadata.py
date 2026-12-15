"""sdk module."""

from dataclasses import dataclass
from typing import final

import dagger
from dagger_clients.core import core

type DaggerTargetVersion = str


@final
@dataclass(frozen=True, slots=True)
class DaggerModuleMetadata:
    """Metadata tracking configuration parameters for a Dagger module.

    Attributes:
        target_version: The required or targeted version string of the Dagger engine.
    """

    target_version: DaggerTargetVersion


async def get_dagger_module_metadata() -> DaggerModuleMetadata:
    """Returns the Dagger module metadata.

    Returns:
        Dagger module metadata.
    """
    try:
        current_module = core().current_module()
        module_source = current_module.source()
        dagger_engine_version = await module_source.as_module_source().engine_version()
        return DaggerModuleMetadata(target_version=dagger_engine_version)
    except dagger.QueryError:
        # TODO: https://github.com/dagger/dagger/issues/13054. Needed for
        # dagger-in-dagger tests where core().current_module() raises QueryError.
        dagger_version = "v1.0.0-beta.31"
        return DaggerModuleMetadata(target_version=dagger_version)
