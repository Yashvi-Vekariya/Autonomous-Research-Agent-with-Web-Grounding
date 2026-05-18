"""Structured logging setup for API and agent execution."""

import logging
import sys
import time
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from rich.logging import RichHandler

from backend.core.config import get_settings


def configure_logging() -> None:
    """Configure rich console logging once at process startup."""

    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(rich_tracebacks=True, markup=True)],
        force=True,
    )


def get_logger(name: str) -> logging.Logger:
    """Return a named application logger."""

    return logging.getLogger(name)


async def logging_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Log request method, path, status, and timing."""

    logger = get_logger("api.request")
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.exception(
            "request_failed method=%s path=%s elapsed_ms=%.2f",
            request.method,
            request.url.path,
            elapsed_ms,
        )
        raise

    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "request_completed method=%s path=%s status=%s elapsed_ms=%.2f",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response


def excepthook(exc_type: type[BaseException], exc: BaseException, tb: object) -> None:
    logging.getLogger("app").exception("uncaught_exception", exc_info=(exc_type, exc, tb))


sys.excepthook = excepthook

