"""Shared SCM types, SDK function parameter reflection, and common helpers."""

from dataclasses import dataclass
from enum import StrEnum, unique
from inspect import Parameter, signature
from pathlib import PurePosixPath
from types import FunctionType
from typing import Annotated, Any, Final, final, get_args, get_origin

import dagger
from dagger_clients.core import Changeset, Directory, Secret
from packaging.version import Version

from ..case import to_kebab_case

# PINNED: dagger-for-github action version (2026/11/22)
DAGGER_FOR_GITHUB_ACTION_VERSION: Final = Version("8.4.1")
# PINNED: checkout action version (2026/11/22)
CHECKOUT_ACTION_VERSION: Final = Version("7.0.1")
MATCHING_TAGS_REGEX: Final = r"v[0-9]+\.[0-9]+\.[0-9]+"


@dagger.enum_type
@final
@unique
class SCM(StrEnum):
    """SCM options."""

    GITHUB = "github"
    GITLAB = "gitlab"


@final
@dataclass(frozen=True, slots=True)
class SDKModuleFunctionParameter:
    """SDKModuleFunctionParameter class."""

    name: str
    option: str
    description: str
    default: str | None
    is_secret: bool


type SDKModuleFunctionParameters = tuple[SDKModuleFunctionParameter, ...]


def __unwrap_annotated(annotation: Any) -> Any:
    """Unwrap `typing.Annotated` to retrieve the underlying type annotation.

    Args:
        annotation: Type annotation to unwrap.

    Returns:
        Unwrapped annotation or original value.
    """
    if get_origin(annotation) is Annotated and (args := get_args(annotation)):
        return args[0]
    return annotation


def _is_secret_type(param_type: Any) -> bool:
    """Check if a parameter type or annotation represents a Dagger Secret.

    Args:
        param_type: Parameter type or annotation to inspect.

    Returns:
        `True` if the type is a Dagger `Secret`, `False` otherwise.
    """
    unwrapped = __unwrap_annotated(param_type)
    return unwrapped is Secret or unwrapped == "dagger_clients.core.Secret"


def _normalize_default(default: Any) -> str | None:
    """Normalize a function parameter default value to a CLI-friendly string.

    Args:
        default: Parameter default value from `inspect.Parameter`.

    Returns:
        Normalized string value, or `None` if empty or `None`.
    """
    if default is Parameter.empty or default is None:
        return None
    if isinstance(default, bool):
        return str(default).lower()
    return str(default)


def get_sdk_module_function_parameters(
    sdk_module_function: FunctionType,
) -> SDKModuleFunctionParameters:
    """Get SDK module function parameters.

    Args:
        sdk_module_function: SDK module function to inspect.

    Returns:
        Sorted tuple of extracted module function parameters.

    Raises:
        ValueError: If a parameter lacks an annotation or `dagger.Doc` metadata.
        TypeError: If parameter metadata is not a `dagger.Doc` instance.
    """
    parameters: list[SDKModuleFunctionParameter] = []
    for parameter in signature(sdk_module_function).parameters.values():
        if parameter.name == "self":
            continue
        if parameter.annotation is Parameter.empty:
            msg = (
                f"Parameter {parameter.name} of function {sdk_module_function} has no "
                "annotations."
            )
            raise ValueError(msg)

        metadata = getattr(parameter.annotation, "__metadata__", ())
        if not metadata:
            msg = (
                f"Parameter {parameter.name} of function {sdk_module_function} must "
                "contain annotation metadata description"
            )
            raise ValueError(msg)
        if not isinstance(metadata[0], dagger.Doc):
            msg = (
                f"Parameter {parameter.name} of function {sdk_module_function} must "
                f"contain annotation metadata description of type {dagger.Doc}"
            )
            raise TypeError(msg)

        if parameter.default is None:
            continue

        parameters.append(
            SDKModuleFunctionParameter(
                name=parameter.name,
                option=f"--{to_kebab_case(parameter.name)}",
                description=metadata[0].documentation,
                default=_normalize_default(parameter.default),
                is_secret=_is_secret_type(parameter.annotation),
            )
        )
    return tuple(sorted(parameters, key=lambda param: param.name))


def build_export_chain(
    sdk_module_name: str,
    sdk_module_function: FunctionType,
    export_path: PurePosixPath | None,
) -> tuple[str, ...]:
    """Build CLI export args if `export_path` is set and return type is valid.

    Args:
        sdk_module_name: SDK module name.
        sdk_module_function: SDK module function to inspect.
        export_path: Target export path, if set.

    Returns:
        CLI export argument tuple, or an empty tuple.

    Raises:
        ValueError: If `export_path` is set and return type is not `Changeset` or
            `Directory`.
    """
    if export_path is None:
        return ()
    return_type = __unwrap_annotated(signature(sdk_module_function).return_annotation)
    if return_type not in (Changeset, Directory):
        msg = (
            f"Invalid `export_path` argument for SDK module function "
            f"{to_kebab_case(sdk_module_function.__name__)} from module "
            f"{sdk_module_name} with return type {return_type}"
        )
        raise ValueError(msg)
    return (f"export --path=./{export_path}",)
