"""Helpers for generating and merging uv.toml files."""

from collections.abc import MutableMapping
from typing import Self

from tomlkit import document, dumps, parse, table
from tomlkit.toml_document import TOMLDocument

from .common import merge_toml_table


class UvToml:
    """Represent a uv.toml document and its operations."""

    def __init__(self, toml_document: TOMLDocument) -> None:
        """Store a parsed or newly generated document."""
        self._document = toml_document

    @classmethod
    def build(cls) -> Self:
        """Build a uv.toml document with Shiryu's defaults."""
        result = cls(document())
        result.set_audit_ignore([])
        return result

    @classmethod
    def from_string(cls, contents: str) -> Self:
        """Parse an existing uv.toml document, retaining formatting."""
        return cls(parse(contents))

    def set_audit_ignore(self, advisories: list[str]) -> None:
        """Set the list of ignored audit advisories."""
        if "audit" not in self._document:
            self._document.add("audit", table())
        audit = self._document["audit"]
        if not isinstance(audit, MutableMapping):
            msg = "Incompatible TOML table at audit"
            raise ValueError(msg)
        audit["ignore"] = advisories

    def merge(self, generated: Self) -> None:
        """Add missing generated settings while preserving existing ones."""
        merge_toml_table(self._document, generated._document)

    def to_string(self) -> str:
        """Serialize the document with its comments and formatting."""
        return dumps(self._document)
