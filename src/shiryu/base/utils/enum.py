"""enum module."""

from collections.abc import Mapping
from enum import Enum, unique

type EnumType = type[Enum]


def create_enum(
    name: str, members: Mapping[str, object], *, is_unique: bool = True
) -> EnumType:
    """Programmatically create a dynamic Enum with proper type annotations.

    Args:
        name: The class name for the generated Enum.
        members: A dictionary/mapping of member names to values.
        is_unique: Whether to enforce unique enum values using @unique.

    Returns:
        The generated Enum class type.
    """
    enum_cls = Enum(name, members)
    return unique(enum_cls) if is_unique else enum_cls
