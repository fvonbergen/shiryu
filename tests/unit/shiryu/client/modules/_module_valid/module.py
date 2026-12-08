"""module module."""

from shiryu.client.module import SDKClientModule


class DummySDKClientModule(SDKClientModule):
    """Test subclass of SDKClientModule."""


sdk_module = DummySDKClientModule
