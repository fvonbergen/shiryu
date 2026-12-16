"""Helpers for generating and merging ruff.toml files."""

from typing import Self

from tomlkit import array, document, dumps, parse, table
from tomlkit.items import Array
from tomlkit.toml_document import TOMLDocument

from .common import merge_toml_table

_SELECT = (
    ("A", "flake8-builtins"),
    ("ARG", "flake8-unused-arguments"),
    ("ASYNC", "flake8-async"),
    ("B", "flake8-bugbear"),
    ("C4", "flake8-comprehensions"),
    ("C90", "mccabe (complexity)"),
    ("D", "pydocstyle"),
    ("E", "pycodestyle errors"),
    ("EM", "flake8-errmsg"),
    ("F", "Pyflakes"),
    ("FA", "flake8-future-annotations"),
    ("FURB", "refurb"),
    ("I", "isort"),
    ("N", "pep8-naming"),
    ("PERF", "Perflint"),
    ("PIE", "flake8-pie"),
    ("PLR", "Pylint Refactor"),
    ("PLW", "Pylint Warning"),
    ("PT", "flake8-pytest-style"),
    ("PTH", "flake8-use-pathlib"),
    ("RET", "flake8-return"),
    ("RUF", "Ruff-specific rules"),
    ("S", "flake8-bandit (security)"),
    ("SIM", "flake8-simplify"),
    ("T10", "flake8-debugger"),
    ("TC", "flake8-type-checking"),
    ("UP", "pyupgrade"),
    ("W", "pycodestyle warnings"),
)
_IGNORE = (
    ("D203", "one-blank-line-before-class (conflicts with D211)"),
    ("D212", "multi-line-summary-first-line (conflicts with D213)"),
    ("RET504", "unnecessary-assign"),
)
_TEST_IGNORE = (
    ("ARG001", "Allow unused fixture and callback arguments"),
    ("S101", "Ignore assert warnings in all test files"),
)


def _commented_rules(rules: tuple[tuple[str, str], ...]) -> Array:
    """Create a multiline array with rule descriptions."""
    result = array().multiline(True)
    for rule, description in rules:
        result.add_line(rule, indent="  ", comment=description)
    return result


class RuffToml:
    """Represent a ruff.toml document."""

    def __init__(self, toml_document: TOMLDocument) -> None:
        """Store a parsed or generated document."""
        self._document = toml_document

    @classmethod
    def build(cls, cache_folder: str, line_length: int, tests_files_path: str) -> Self:
        """Build Ruff configuration with Shiryu's defaults."""
        config = document()
        config.add("cache-dir", cache_folder)
        config.add("respect-gitignore", True)
        config.add("line-length", line_length)
        config.add("extend-exclude", [])
        lint = table()
        lint.add("select", _commented_rules(_SELECT))
        lint.add("ignore", _commented_rules(_IGNORE))
        lint.add("extend-ignore", [])
        pydocstyle = table()
        pydocstyle.add("convention", "google")
        lint.add("pydocstyle", pydocstyle)
        per_file_ignores = table()
        per_file_ignores.add(tests_files_path, _commented_rules(_TEST_IGNORE))
        lint.add("per-file-ignores", per_file_ignores)
        config.add("lint", lint)
        return cls(config)

    @classmethod
    def from_string(cls, contents: str) -> Self:
        """Parse an existing configuration, retaining formatting."""
        return cls(parse(contents))

    def set_line_length(self, line_length: int) -> None:
        """Set the maximum source code line length."""
        self._document["line-length"] = line_length

    def merge(self, generated: Self) -> None:
        """Add missing generated settings while preserving existing ones."""
        merge_toml_table(self._document, generated._document)

    def to_string(self) -> str:
        """Serialize the configuration with comments and formatting."""
        return dumps(self._document)
