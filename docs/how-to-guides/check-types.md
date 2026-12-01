---
title: Check types
---

This guide shows how to find type errors in your code before they become bugs.

Shiryu uses [ty](https://docs.astral.sh/ty/), a fast type checker for Python. ty reads the type
hints in your code (`name: str`, `-> str`) and reports operations that cannot work, such as
adding a number to a string or calling a function with the wrong arguments.

## Before you start

- A project created with Shiryu, with Shiryu installed in it (there is a `dagger.toml` file in
  the project root). See [Your first Python project](../tutorials/first-python-project.md).
- Run every command from the root folder of the project.

## Run the type checker

```bash
dagger check "dag://?check=shiryu/python/checker/check"
```

ty checks both `src/` and `tests/`, as configured in `ty.toml`.

## Read a type error

Take this function, which tries to add `1` to a string:

```python
def shout(name: str) -> str:
    """Greet loudly.

    Args:
        name: Name of the person.

    Returns:
        The greeting in upper case.
    """
    return greet(name).upper() + 1
```

The check fails and shows where and why:

```plaintext
  ┃ error[unsupported-operator]: Unsupported `+` operation
  ┃   --> src/hello_shiryu/greeting.py:37:12
  ┃    |
  ┃ 37 |     return greet(name).upper() + 1
  ┃    |            -------------------^^^-
  ┃    |            |                     |
  ┃    |            |                     Has type `Literal[1]`
  ┃    |            Has type `str`
  ┃
  ┃ Found 1 diagnostic
```

- The first line gives the rule (`unsupported-operator`) and a summary.
- `-->` gives the file, line and column.
- The drawing under the code shows the type of each side of the operation.

Look up any rule in the [ty rules reference](https://docs.astral.sh/ty/reference/rules/).

## Fix common type errors

| Error                     | Typical cause                    | Fix                         |
|---------------------------|----------------------------------|-----------------------------|
| `unsupported-operator`    | Mixing types: `"a" + 1`          | Convert one side: `str(1)`. |
| `invalid-argument-type`   | Wrong argument type              | Pass the expected type.     |
| `invalid-explicit-return` | Return value does not match `->` | Fix the value or the hint.  |
| `import-not-found`        | Package not installed            | Add it as a dependency.     |
| `missing-union-attribute` | Value may be `None`              | Check `is not None` first.  |

These names come from real runs of the ty version that Shiryu pins. ty is young and its rule
names still change between versions, so trust the name in your own output.

## Add type hints to get more out of it

ty can only check what it knows. Functions without hints are mostly unchecked, so add hints to
every parameter and return value:

```python
def greet(name: str) -> str:
    ...
```

For values that can be missing, use `| None` and check before using them:

```python
def find_user(user_id: int) -> str | None:
    ...


name = find_user(42)
if name is not None:
    print(name.upper())
```

## Silence a false positive

If ty is wrong about a specific line, silence that rule on that line only, and explain why:

```python
value = legacy_api()  # ty: ignore[invalid-assignment] - legacy API lacks hints
```

## Related

- [Lint and fix code](lint-code.md)
- [Run unit tests](run-unit-tests.md)
- [Run the project checks](run-checks.md)
