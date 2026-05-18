"""Retry helpers for flaky model and network operations."""

from collections.abc import Awaitable, Callable
from typing import TypeVar

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

T = TypeVar("T")


def retry_async(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
    """Apply a consistent async retry policy to external calls."""

    return retry(
        retry=retry_if_exception_type(Exception),
        wait=wait_exponential_jitter(initial=1, max=10),
        stop=stop_after_attempt(3),
        reraise=True,
    )(func)

