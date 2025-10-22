from __future__ import annotations
from typing import Protocol, TYPE_CHECKING

# Use a TYPE_CHECKING block to import types for static analysis without
# creating a circular import at runtime.
if TYPE_CHECKING:
    from .types import (
        HookArgs,
        ParamCallbackArgs,
        ServicePollArgs,
        ServiceRequestArgs,
        ServiceResponseArgs
    )


class HookCallback(Protocol):
    """Protocol for a callback that hooks into all incoming messages."""

    def __call__(self, args: 'HookArgs') -> None: ...


class ParamCallback(Protocol):
    """Protocol for a callback that handles parameter subscription updates."""

    def __call__(self, args: 'ParamCallbackArgs') -> None: ...


class ServicePollCallback(Protocol):
    """Protocol for a callback that handles service polling."""

    def __call__(self, args: 'ServicePollArgs') -> None: ...


class ServiceRequestCallback(Protocol):
    """Protocol for a callback that handles incoming service requests."""

    def __call__(self, args: 'ServiceRequestArgs') -> None: ...


class ServiceResponseCallback(Protocol):
    """Protocol for a callback that handles incoming service responses."""

    def __call__(self, args: 'ServiceResponseArgs') -> None: ...
