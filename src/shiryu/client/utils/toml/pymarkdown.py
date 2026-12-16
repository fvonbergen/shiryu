"""Helpers for generating and merging .pymarkdown.toml files."""

from typing import Self

from tomlkit import document, dumps, parse, table
from tomlkit.toml_document import TOMLDocument

from .common import merge_toml_table


class PyMarkdownToml:
    """Represent a .pymarkdown.toml document."""

    def __init__(self, toml_document: TOMLDocument) -> None:
        """Store a parsed or generated document."""
        self._document = toml_document

    @classmethod
    def build(cls, line_length: int) -> Self:
        """Build PyMarkdown configuration with Shiryu's defaults."""
        config = document()
        tool = table()
        pymarkdown = table()
        plugins = table()
        md013 = table()
        md013.add("line_length", line_length)
        md013.add("table_line_length", line_length)
        plugins.add("MD013", md013)
        pymarkdown.add("plugins", plugins)
        tool.add("pymarkdown", pymarkdown)
        config.add("tool", tool)
        return cls(config)

    @classmethod
    def from_string(cls, contents: str) -> Self:
        """Parse an existing configuration, retaining formatting."""
        return cls(parse(contents))

    def set_line_lengths(self, line_length: int, table_line_length: int) -> None:
        """Set the MD013 line length limits."""
        generated = self.build(line_length)
        merge_toml_table(self._document, generated._document)
        md013 = self._document["tool"]["pymarkdown"]["plugins"]["MD013"]
        md013["line_length"] = line_length
        md013["table_line_length"] = table_line_length

    def merge(self, generated: Self) -> None:
        """Add missing generated settings while preserving existing ones."""
        merge_toml_table(self._document, generated._document)

    def to_string(self) -> str:
        """Serialize the configuration with comments and formatting."""
        return dumps(self._document)
