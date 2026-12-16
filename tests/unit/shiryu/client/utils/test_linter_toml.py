"""Tests for Ruff and PyMarkdown TOML generation."""

import tomllib

import pytest
from tomlkit.exceptions import ParseError

from shiryu.client.utils.toml.pymarkdown import PyMarkdownToml
from shiryu.client.utils.toml.ruff import RuffToml


def test_ruff_defaults_match_template() -> None:
    """Keep all generated settings and rule comments."""
    actual = RuffToml.build(".ruff_cache", 88, "tests/unit/**/test_*.py").to_string()
    expected_rules = [
        "A",
        "ARG",
        "ASYNC",
        "B",
        "C4",
        "C90",
        "D",
        "E",
        "EM",
        "F",
        "FA",
        "FURB",
        "I",
        "N",
        "PERF",
        "PIE",
        "PLR",
        "PLW",
        "PT",
        "PTH",
        "RET",
        "RUF",
        "S",
        "SIM",
        "T10",
        "TC",
        "UP",
        "W",
    ]
    assert tomllib.loads(actual) == {
        "cache-dir": ".ruff_cache",
        "respect-gitignore": True,
        "line-length": 88,
        "extend-exclude": [],
        "lint": {
            "select": expected_rules,
            "ignore": ["D203", "D212", "RET504"],
            "extend-ignore": [],
            "pydocstyle": {"convention": "google"},
            "per-file-ignores": {"tests/unit/**/test_*.py": ["ARG001", "S101"]},
        },
    }
    assert "# flake8-builtins" in actual
    assert "# Ignore assert warnings in all test files" in actual


def test_pymarkdown_defaults_match_template() -> None:
    """Keep the original generated configuration."""
    expected = (
        "[tool.pymarkdown]\n"
        "plugins.MD013.line_length = 100\n"
        "plugins.MD013.table_line_length = 100\n"
    )
    assert tomllib.loads(PyMarkdownToml.build(100).to_string()) == tomllib.loads(
        expected
    )


def test_ruff_merge_preserves_values_and_comments() -> None:
    """Preserve existing values and make repeated merges idempotent."""
    config = RuffToml.from_string('[lint]\nselect = ["F"] # custom\n')
    generated = RuffToml.build(".ruff_cache", 88, "tests/unit/**/test_*.py")
    config.merge(generated)
    result = config.to_string()
    assert "# custom" in result
    assert tomllib.loads(result)["lint"]["select"] == ["F"]
    config.merge(generated)
    assert config.to_string() == result


def test_pymarkdown_merge_preserves_values_and_comments() -> None:
    """Preserve existing values and make repeated merges idempotent."""
    config = PyMarkdownToml.from_string(
        "[tool.pymarkdown]\n"
        "plugins.MD013.line_length = 120 # custom\n"
        "plugins.MD013.table_line_length = 130\n"
    )
    generated = PyMarkdownToml.build(100)
    config.merge(generated)
    result = config.to_string()
    assert "# custom" in result
    md013 = tomllib.loads(result)["tool"]["pymarkdown"]["plugins"]["MD013"]
    assert md013 == {"line_length": 120, "table_line_length": 130}
    config.merge(generated)
    assert config.to_string() == result


def test_modify_and_reject_invalid_configs() -> None:
    """Allow configuration changes and surface invalid TOML and conflicts."""
    ruff = RuffToml.build(".ruff_cache", 88, "tests/unit/**/test_*.py")
    expected_line_length = 120
    ruff.set_line_length(expected_line_length)
    assert tomllib.loads(ruff.to_string())["line-length"] == expected_line_length
    markdown = PyMarkdownToml.from_string("")
    markdown.set_line_lengths(120, 130)
    md013 = tomllib.loads(markdown.to_string())["tool"]["pymarkdown"]["plugins"][
        "MD013"
    ]
    assert md013 == {"line_length": 120, "table_line_length": 130}
    for config_type in (RuffToml, PyMarkdownToml):
        with pytest.raises(ParseError):
            config_type.from_string("[invalid")
    with pytest.raises(ValueError, match="Incompatible TOML table at lint"):
        RuffToml.from_string('lint = "invalid"\n').merge(ruff)
