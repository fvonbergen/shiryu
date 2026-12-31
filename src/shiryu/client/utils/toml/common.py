"""Shared helpers for preserving existing TOML configuration."""

from copy import deepcopy
from typing import Any

from tomlkit import dumps, parse
from tomlkit.container import OutOfOrderTableProxy
from tomlkit.items import InlineTable, Table
from tomlkit.toml_document import TOMLDocument

type TOMLTable = TOMLDocument | Table | InlineTable | OutOfOrderTableProxy


def add_toml_entry(existing: TOMLTable, key: str, value: Any) -> None:
    """Add an entry using the mutation API supported by the table type."""
    add = getattr(existing, "add", None)
    if callable(add):
        add(key, value)
    else:
        existing[key] = value


def merge_toml_table(
    existing: TOMLTable,
    generated: TOMLTable,
    *,
    skip: frozenset[str] = frozenset(),
    path: tuple[str, ...] = (),
) -> None:
    """Add missing entries recursively, preserving existing values and lists.

    Args:
        existing: Document or table to preserve and extend.
        generated: Document or table containing generated defaults.
        skip: Missing keys not to add at this level.
        path: Current key path, used to identify incompatible tables.

    Raises:
        ValueError: If a table conflicts with a non-table value.
    """
    for key, generated_value in generated.items():
        if key not in existing:
            if key not in skip:
                add_toml_entry(existing, key, deepcopy(generated_value))
            continue

        existing_value = existing[key]
        generated_is_table = isinstance(
            generated_value, (Table, InlineTable, OutOfOrderTableProxy)
        )
        existing_is_table = isinstance(
            existing_value, (Table, InlineTable, OutOfOrderTableProxy)
        )
        if generated_is_table != existing_is_table:
            key_path = ".".join((*path, key))
            msg = f"Incompatible TOML table at {key_path}"
            raise ValueError(msg)
        if generated_is_table and existing_is_table:
            merge_toml_table(existing_value, generated_value, path=(*path, key))


def merge_toml(existing_contents: str, generated_contents: str) -> str:
    """Merge generated TOML defaults into an existing document.

    Args:
        existing_contents: Existing TOML contents.
        generated_contents: Generated TOML contents.

    Returns:
        Serialized TOML with existing values and missing generated entries.
    """
    existing = parse(existing_contents)
    merge_toml_table(existing, parse(generated_contents))
    return dumps(existing)
