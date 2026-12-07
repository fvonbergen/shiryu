"""vcs module."""

from typing import Final

from ..._package import SDK_PACKAGE_NAME

VCS_PRIMARY_BRANCH: Final = "main"
VCS_TARGET_REF: Final = f"refs/heads/{VCS_PRIMARY_BRANCH}"
VCS_USER_NAME_DEFAULT: Final = SDK_PACKAGE_NAME
VCS_USER_EMAIL_DEFAULT: Final = f"noreply@{VCS_USER_NAME_DEFAULT}.local"
