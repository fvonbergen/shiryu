"""case module."""

import re


def _split_into_words(string: str) -> list[str]:
    """Internal helper to split any string identifier into separate word tokens.

    Args:
        string: The raw input string to split into words.

    Returns:
        A list of lower-level word tokens extracted from the input string.
    """
    # Handle acronyms and consecutive capitals (e.g., "HTTPRequest" -> "HTTP_Request")
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", string)
    # Handle camelCase transitions (e.g., "camelCase" -> "camel_Case")
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    # Replace non-alphanumeric characters with underscores
    s = re.sub(r"[^a-zA-Z0-9]+", "_", s)
    # Tokenize by underscores
    return [word for word in s.split("_") if word]


def to_kebab_case(string: str) -> str:
    """Convert snake, camel, Pascal, or space-separated strings to kebab-case.

    Args:
        string: An input string.

    Returns:
        A kebab-case string (e.g., "lint-code").
    """
    words = _split_into_words(string)
    return "-".join(words).lower()


def to_snake_case(string: str) -> str:
    """Convert camel, Pascal, kebab, or space-separated strings to snake_case.

    Args:
        string: An input string.

    Returns:
        A snake_case string (e.g., "lint_code").
    """
    words = _split_into_words(string)
    return "_".join(words).lower()
