"""test_case module."""

from shiryu.base.utils.case import to_kebab_case, to_snake_case


def __any_case_to_snake_or_kebab_case_test_examples(
    separator: str,
) -> set[tuple[str, str]]:
    """Build input to snake or kebab case test examples.

    Args:
        separator: Snake (_) or kebab (-) case separator.

    Returns:
        Any case to snake or kebab case test examples.
    """
    return {
        ("", ""),
        ("a", "a"),
        ("aa", "aa"),
        ("aA", f"a{separator}a"),
        ("aaa", "aaa"),
        ("aAa", f"a{separator}aa"),
        ("aaA", f"aa{separator}a"),
        ("aAA", f"a{separator}aa"),
        ("A", "a"),
        ("Aa", "aa"),
        ("AA", "aa"),
        ("Aaa", "aaa"),
        ("AAa", f"a{separator}aa"),
        ("AaA", f"aa{separator}a"),
        ("AAA", "aaa"),
    }


def __snake_to_kebab_case_test_examples() -> set[tuple[str, str]]:
    """Build snake case to kebab case test examples.

    Returns:
        Snake case to kebab case test examples.
    """
    return {
        ("a", "a"),
        ("aa", "aa"),
        ("a_a", "a-a"),
        ("aaa", "aaa"),
        ("a_aa", "a-aa"),
        ("aa_a", "aa-a"),
        ("a_a_a", "a-a-a"),
    }


def test_to_snake_case() -> None:
    """Test string conversion to snake_case."""
    snake_case_separator = "_"
    for test_example in __any_case_to_snake_or_kebab_case_test_examples(
        snake_case_separator
    ):
        assert to_snake_case(test_example[0]) == test_example[1], (
            f"Test example failed: {test_example}"
        )


def test_to_kebab_case() -> None:
    """Test string conversion to kebab-case."""
    kebab_case_separator = "-"
    for test_example in __any_case_to_snake_or_kebab_case_test_examples(
        kebab_case_separator
    ):
        assert to_kebab_case(test_example[0]) == test_example[1], (
            f"Test example failed: {test_example}"
        )

    for test_example in __snake_to_kebab_case_test_examples():
        assert to_kebab_case(test_example[0]) == test_example[1], (
            f"Test example failed: {test_example}"
        )
