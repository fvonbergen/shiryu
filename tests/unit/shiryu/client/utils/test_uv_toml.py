"""Tests for uv.toml generation and merging."""

import tomllib

import pytest
from tomlkit.exceptions import ParseError

from shiryu.client.utils.toml.uv import UvToml


def test_build_matches_existing_default() -> None:
    """Generate the same default configuration as the former template."""
    assert UvToml.build().to_string() == "[audit]\nignore = []\n"


def test_merge_preserves_settings_comments_and_is_idempotent() -> None:
    """Keep existing settings and add only missing defaults."""
    existing = UvToml.from_string(
        'resolution = "lowest-direct"\n[audit]\nignore = ["GHSA-custom"] # Keep this\n'
    )
    existing.merge(UvToml.build())
    result = existing.to_string()
    assert "# Keep this" in result
    assert tomllib.loads(result) == {
        "resolution": "lowest-direct",
        "audit": {"ignore": ["GHSA-custom"]},
    }
    existing.merge(UvToml.build())
    assert existing.to_string() == result


def test_merge_adds_missing_audit_defaults() -> None:
    """Add the default audit settings when they are missing."""
    existing = UvToml.from_string('resolution = "lowest-direct"\n')
    existing.merge(UvToml.build())
    assert tomllib.loads(existing.to_string()) == {
        "resolution": "lowest-direct",
        "audit": {"ignore": []},
    }


def test_set_audit_ignore_preserves_other_settings() -> None:
    """Modify the audit ignore list without replacing unrelated settings."""
    config = UvToml.from_string('resolution = "lowest-direct"\n[audit]\nextra = true\n')
    config.set_audit_ignore(["GHSA-custom"])
    assert tomllib.loads(config.to_string()) == {
        "resolution": "lowest-direct",
        "audit": {"extra": True, "ignore": ["GHSA-custom"]},
    }


def test_rejects_invalid_toml_and_conflicting_audit() -> None:
    """Surface invalid TOML and conflicting audit values."""
    with pytest.raises(ParseError):
        UvToml.from_string("[broken")
    config = UvToml.from_string('audit = "invalid"\n')
    with pytest.raises(ValueError, match="Incompatible TOML table at audit"):
        config.merge(UvToml.build())
    with pytest.raises(ValueError, match="Incompatible TOML table at audit"):
        config.set_audit_ignore([])
