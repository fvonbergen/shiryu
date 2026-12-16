"""Tests for cchk.toml generation and merging."""

import tomllib

import pytest
from tomlkit.exceptions import ParseError

from shiryu.client.utils.toml.cchk import CchkToml


def test_build_matches_existing_default() -> None:
    """Generate the same default configuration as the former template."""
    assert CchkToml.build().to_string() == (
        "[commit]\n"
        "subject_max_length = 72\n"
        "subject_min_length = 10\n"
        "body_max_line_length = 72\n"
    )


def test_merge_preserves_settings_comments_and_is_idempotent() -> None:
    """Keep existing settings and add only missing defaults."""
    existing = CchkToml.from_string(
        "[commit]\nsubject_max_length = 100 # Keep this\n"
        '[branch]\nallow_branch_names = ["custom"]\n'
    )
    existing.merge(CchkToml.build())
    result = existing.to_string()
    assert "# Keep this" in result
    assert tomllib.loads(result) == {
        "commit": {
            "subject_max_length": 100,
            "subject_min_length": 10,
            "body_max_line_length": 72,
        },
        "branch": {"allow_branch_names": ["custom"]},
    }
    existing.merge(CchkToml.build())
    assert existing.to_string() == result


def test_set_commit_lengths_preserves_other_settings() -> None:
    """Modify commit limits without replacing unrelated settings."""
    config = CchkToml.from_string("[commit]\ncustom = true\n")
    config.set_commit_lengths(
        subject_max_length=100,
        subject_min_length=5,
        body_max_line_length=80,
    )
    assert tomllib.loads(config.to_string()) == {
        "commit": {
            "custom": True,
            "subject_max_length": 100,
            "subject_min_length": 5,
            "body_max_line_length": 80,
        }
    }


def test_rejects_invalid_toml_and_conflicting_commit() -> None:
    """Surface invalid TOML and conflicting commit values."""
    with pytest.raises(ParseError):
        CchkToml.from_string("[broken")
    config = CchkToml.from_string('commit = "invalid"\n')
    with pytest.raises(ValueError, match="Incompatible TOML table at commit"):
        config.merge(CchkToml.build())
    with pytest.raises(TypeError, match="does not support item assignment"):
        config.set_commit_lengths(
            subject_max_length=72,
            subject_min_length=10,
            body_max_line_length=72,
        )
