"""client module."""

import asyncio
from typing import Final

from dagger_clients.core import CacheSharingMode, Container, Platform, core
from packaging.version import Version

from ....base.utils.dagger.client import APTPackages, container_debian
from ....base.utils.dagger.file import TargetFile

# PINNED: uv version (2026/12/10)
UV_VERSION: Final = Version("0.13.15")
# PINNED: uv lower bound requires python (2026/12/28)
# https://docs.astral.sh/uv/reference/policies/python/#python-versions
UV_LOWER_BOUND_REQUIRES_PYTHON: Final = Version("3.6")


async def container_uv(
    platform: Platform,
    apt_security_audit_file: TargetFile,
    config_file_file: TargetFile,
    *,
    apt_packages: APTPackages = frozenset(),
) -> Container:
    """A uv container.

    Args:
        platform: The container platform.
        apt_security_audit_file: APT security audit file.
        config_file_file: Uv config file.
        apt_packages: The container APT packages.

    Returns:
        A container with uv.
    """
    _config_file_file = config_file_file.file
    container, config_file_file_name = await asyncio.gather(
        container_debian(
            platform,
            apt_security_audit_file,
            apt_packages=frozenset({"pipx", *apt_packages}),
        ),
        _config_file_file.name(),
    )
    venv_path_str = "/opt/.venv"
    container = (
        container.with_mounted_cache(
            "/root/.cache/pipx",
            core().cache_volume("shiryu-pipx"),
            sharing=CacheSharingMode.LOCKED,
        )
        .with_env_variable("PATH", "/root/.local/bin:${PATH}", expand=True)
        .with_exec(["pipx", "install", f"uv=={UV_VERSION}"])
        .with_mounted_cache(
            "/root/.cache/uv",
            core().cache_volume("shiryu-uv"),
            sharing=CacheSharingMode.LOCKED,
        )
        .with_env_variable("UV_LINK_MODE", "copy")
        .with_env_variable("UV_MALWARE_CHECK", "1")
        .with_file(
            str(config_file_file.output_path), _config_file_file, permissions=0o644
        )
        .with_exec(
            ["uv", f"--config-file={config_file_file_name}", "venv", venv_path_str]
        )
        .with_env_variable("UV_PROJECT_ENVIRONMENT", venv_path_str)
    )

    return container
