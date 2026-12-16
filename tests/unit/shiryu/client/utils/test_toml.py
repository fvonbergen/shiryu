"""Tests for shared TOML merging."""

import tomllib

import pytest
from tomlkit.exceptions import ParseError

from shiryu.client.utils.toml.common import merge_toml


def test_merge_preserves_values_lists_comments_and_array_tables() -> None:
    """Keep user settings and extend missing nested tables without duplicates."""
    existing = """\
# User configuration
[project.theme]
features = ["custom"] # Keep this list

[[project.theme.palette]]
scheme = "custom"

[project.theme.font]
text = "Custom"
"""
    generated = """\
[project.theme]
features = ["generated"]
name = "material"

[[project.theme.palette]]
scheme = "default"

[project.theme.font]
text = "Default"
code = "Mono"

[project.plugins]
search = {}
"""
    merged = merge_toml(existing, generated)

    assert "# User configuration" in merged
    assert 'features = ["custom"] # Keep this list' in merged
    assert tomllib.loads(merged) == {
        "project": {
            "theme": {
                "features": ["custom"],
                "name": "material",
                "palette": [{"scheme": "custom"}],
                "font": {"text": "Custom", "code": "Mono"},
            },
            "plugins": {"search": {}},
        }
    }
    assert merge_toml(merged, generated) == merged


@pytest.mark.parametrize(
    ("existing", "generated"),
    [
        ('[tool]\noption = "value"\n', "[tool.option]\nvalue = 1\n"),
        ("[tool.option]\nvalue = 1\n", '[tool]\noption = "value"\n'),
    ],
)
def test_merge_rejects_table_type_conflicts(existing: str, generated: str) -> None:
    """Report a conflicting table path instead of discarding generated settings."""
    with pytest.raises(ValueError, match=r"Incompatible TOML table at tool\.option"):
        merge_toml(existing, generated)


def test_merge_rejects_invalid_toml() -> None:
    """Surface malformed input rather than replacing it with defaults."""
    with pytest.raises(ParseError):
        merge_toml("[broken", "[tool]\nvalue = 1\n")


def test_merge_adds_values_to_out_of_order_table() -> None:
    """Add generated dependency groups to dotted-table input."""
    existing = (
        'dependency-groups.checker = ["ruff>=0.3.0"]\n'
        'dependency-groups.tester = ["pytest>=8.0.0"]\n'
    )
    generated = '[dependency-groups]\ntypes = ["ty>=0.1.0"]\n'

    merged = merge_toml(existing, generated)

    assert tomllib.loads(merged)["dependency-groups"] == {
        "checker": ["ruff>=0.3.0"],
        "tester": ["pytest>=8.0.0"],
        "types": ["ty>=0.1.0"],
    }
