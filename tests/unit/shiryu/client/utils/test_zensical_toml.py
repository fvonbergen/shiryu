"""Tests for Zensical TOML generation and merging."""

import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

from shiryu.client.utils.toml.zensical import ZensicalSettings, ZensicalToml


@pytest.fixture
def settings() -> ZensicalSettings:
    """Provide representative project settings."""
    return ZensicalSettings(
        project_name="project",
        authors="Author",
        site_path="site",
        docs_path="docs",
        source_path="src",
        nav_file="SUMMARY.md",
        line_length=88,
        source_module_path="src/project",
        api_title="API Reference",
        api_path="reference/api-reference",
    )


def test_defaults_match_original_template(settings: ZensicalSettings) -> None:
    """Preserve the original template defaults."""
    expected = Path(__file__).parent / "fixtures" / "zensical-default.toml"
    actual = ZensicalToml.build(settings).to_string()
    assert tomllib.loads(actual) == tomllib.loads(expected.read_text())
    assert "navigation.tabs.sticky" in actual
    assert 'favicon = "docs/assets/favicon.png"' in actual


def test_special_characters_are_escaped(settings: ZensicalSettings) -> None:
    """Serialize special characters in project metadata."""
    settings = replace(
        settings,
        project_name='Project "quoted" \\ folder',
        authors='Someone "named"',
    )
    parsed = tomllib.loads(ZensicalToml.build(settings).to_string())
    assert parsed["project"]["site_name"] == settings.project_name
    assert parsed["project"]["site_author"] == settings.authors


def test_merge_preserves_existing_values_and_is_idempotent(
    settings: ZensicalSettings,
) -> None:
    """Preserve existing values across repeated merges."""
    existing = ZensicalToml.from_string(
        '# Existing configuration\n[project]\nsite_name = "Custom"\n'
        '[project.theme]\nfeatures = ["custom"]\n'
    )
    defaults = ZensicalToml.build(settings)
    existing.merge(defaults)
    merged = existing.to_string()
    parsed = tomllib.loads(merged)
    assert parsed["project"]["site_name"] == "Custom"
    assert parsed["project"]["theme"]["features"] == ["custom"]
    assert parsed["project"]["site_author"] == settings.authors
    assert "# Existing configuration" in merged
    existing.merge(defaults)
    assert existing.to_string() == merged


def test_merge_reports_table_conflicts(settings: ZensicalSettings) -> None:
    """Reject incompatible table values."""
    existing = ZensicalToml.from_string('project = "not a table"\n')
    with pytest.raises(ValueError, match="Incompatible TOML table at project"):
        existing.merge(ZensicalToml.build(settings))
