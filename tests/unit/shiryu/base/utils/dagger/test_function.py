"""test_function module."""

from enum import Enum

import dagger
import pytest
from dagger_clients.core import Directory, core

from shiryu.base.utils.dagger.function import DaggerBase, add_enum_values_as_methods


@dagger.object_type
class _DummyTarget:
    """Minimal Dagger object instantiated by generated methods."""

    source: Directory
    project_name: str

    @dagger.function
    async def name(self) -> str:
        """Return the project name."""
        return self.project_name


class _Options(Enum):
    """Sample enum options."""

    BUILD = _DummyTarget


@pytest.mark.asyncio
async def test_dagger_base_create(dagger_session: dagger.Session) -> None:
    """Verify DaggerBase.create builds a DaggerBase from the active workspace.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    ws = core().current_workspace()

    instance = await DaggerBase.create(ws)

    assert instance.project_name
    assert isinstance(instance.source, Directory)


@pytest.mark.asyncio
async def test_add_enum_values_as_methods(dagger_session: dagger.Session) -> None:
    """Verify generated Dagger function method instantiates the enum target.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """

    @add_enum_values_as_methods(_Options)
    @dagger.object_type
    class _Decorated(DaggerBase):
        """Decorated Dagger object."""

    project_name = "dummy-project-name"
    # NOTE: Type checkers cannot infer __init__ synthesized by @dagger.object_type.
    decorated = _Decorated(
        source=core().directory().with_new_file("file.md", "hello"),  # ty: ignore[unknown-argument]
        project_name=project_name,  # ty: ignore[unknown-argument]
    )
    # NOTE: Type checkers cannot infer build synthesized by @add_enum_values_as_methods.
    target = decorated.build()  # ty: ignore[missing-attribute]

    assert isinstance(target, _DummyTarget)
    assert await target.name() == project_name
