"""Helpers for generating and merging cchk.toml files."""

from typing import Self

from tomlkit import document, dumps, parse, table
from tomlkit.toml_document import TOMLDocument

from .common import merge_toml_table


class CchkToml:
    """Represent a cchk.toml document and its operations."""

    def __init__(self, toml_document: TOMLDocument) -> None:
        """Store a parsed or newly generated document."""
        self._document = toml_document

    @classmethod
    def build(cls) -> Self:
        """Build a cchk.toml document with Shiryu's defaults."""
        result = cls(document())
        result.set_commit_lengths(
            subject_max_length=72,
            subject_min_length=10,
            body_max_line_length=72,
        )
        return result

    @classmethod
    def from_string(cls, contents: str) -> Self:
        """Parse an existing cchk.toml document, retaining formatting."""
        return cls(parse(contents))

    def set_commit_lengths(
        self,
        *,
        subject_max_length: int,
        subject_min_length: int,
        body_max_line_length: int,
    ) -> None:
        """Set the commit subject and body length limits."""
        if "commit" not in self._document:
            self._document.add("commit", table())
        commit = self._document["commit"]
        commit["subject_max_length"] = subject_max_length
        commit["subject_min_length"] = subject_min_length
        commit["body_max_line_length"] = body_max_line_length

    def merge(self, generated: Self) -> None:
        """Add missing generated settings while preserving existing ones."""
        merge_toml_table(self._document, generated._document)

    def to_string(self) -> str:
        """Serialize the document with its comments and formatting."""
        return dumps(self._document)
