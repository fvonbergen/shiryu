"""enum module."""

from collections.abc import Mapping
from enum import Enum, unique

type EnumType = type[Enum]


def get_enum_keys(enum: EnumType) -> set[str]:
    """Get a set of the enumeration keys.

    Args:
        enum: Enumeration class.

    Returns:
        A set of enumeration keys.
    """
    return set(enum.__members__)


def get_enum_values(enum: EnumType) -> set[object]:
    """Get a set of the enumeration values.

    Args:
        enum: Enumeration class.

    Returns:
        A set of enumeration values.
    """
    return {element.value for element in enum}


def get_enum_elements(enum: EnumType) -> set[Enum]:
    """Get a set of enumeration elements.

    Args:
        enum: Enumeration class.

    Returns:
        A set of enumeration key value.
    """
    return set(enum)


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
