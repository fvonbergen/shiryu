"""Tests for merging generated TOML files in Dagger directories."""

import tomllib

import dagger
import pytest
from dagger_clients.core import core

from shiryu.client.module import SDKClientModule


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "path",
    [
        "ruff.toml",
        "ty.toml",
        "cchk.toml",
        ".pymarkdown.toml",
        ".cz.toml",
        "zensical.toml",
    ],
)
async def test_merge_generated_toml_files(
    dagger_session: dagger.Session, path: str
) -> None:
    """Apply shared preservation to each generated tool configuration."""
    source = (
        core().directory().with_new_file(path, '[tool]\nlist = ["custom"] # Keep\n')
    )
    generated = (
        core()
        .directory()
        .with_new_file(path, '[tool]\nlist = ["default"]\nmissing = true\n')
    )

    merged = await SDKClientModule._merge_generated_files(generated, source)
    contents = await merged.file(path).contents()

    assert "# Keep" in contents
    assert tomllib.loads(contents) == {"tool": {"list": ["custom"], "missing": True}}


@pytest.mark.asyncio
async def test_ungenerated_toml_is_not_added(
    dagger_session: dagger.Session,
) -> None:
    """Leave other modules' existing TOML files outside the generated directory."""
    source = core().directory().with_new_file("ruff.toml", "line-length = 120\n")

    merged = await SDKClientModule._merge_generated_files(core().directory(), source)

    assert not await merged.exists("ruff.toml")
