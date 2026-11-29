"""sdk module."""

import asyncio
from dataclasses import dataclass
from typing import final

import dagger
from dagger_clients.core import core


@final
@dataclass(frozen=True, slots=True)
class DaggerModuleMetadata:
    """Metadata tracking configuration parameters for a Dagger module.

    Attributes:
        target_version: The required or targeted version string of the Dagger engine.
        git_ref_name: The Git reference name for the module.
    """

    target_version: str
    git_ref_name: str


def __normalize_git_ref_name(raw_git_ref_name: str) -> str:
    """Strip standard Git ref name prefixes.

    Args:
      raw_git_ref_name: Git ref string (e.g., `refs/heads/main`).

    Returns:
      Stripped Git ref name, or `raw_git_ref_name` if no prefix matches.

    Raises:
      ValueError: If `raw_git_ref_name` is empty.
    """
    if not raw_git_ref_name:
        msg = "raw_git_ref_name must be a non-empty string"
        raise ValueError(msg)
    for prefix in ("refs/heads/", "refs/tags/"):
        if raw_git_ref_name.startswith(prefix):
            return raw_git_ref_name.removeprefix(prefix)
    return raw_git_ref_name


async def get_dagger_module_metadata() -> DaggerModuleMetadata:
    """Returns the Dagger module metadata.

    Returns:
        Dagger module metadata.
    """
    try:
        current_module = core().current_module()
        module_source = current_module.source()
        dagger_engine_version, git_ref_name = await asyncio.gather(
            module_source.as_module_source().engine_version(),
            current_module.git_ref().name(),
        )
        return DaggerModuleMetadata(
            target_version=dagger_engine_version,
            git_ref_name=__normalize_git_ref_name(git_ref_name),
        )
    except dagger.QueryError:
        # TODO: https://github.com/dagger/dagger/issues/13054. Needed for
        # dagger-in-dagger tests where core().current_module() raises QueryError.
        dagger_version = "v1.0.0-beta.31"
        git_ref_name = "undefined"
        return DaggerModuleMetadata(
            target_version=dagger_version, git_ref_name=git_ref_name
        )
