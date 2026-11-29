"""main module."""

from typing import final

import dagger

from .client import SDKClient


@dagger.object_type
@final
class Shiryu(SDKClient):
    """Shiryu class."""
