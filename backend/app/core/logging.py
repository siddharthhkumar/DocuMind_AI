"""
Structured logging configuration using structlog + rich.
"""

import logging
import sys

import structlog
from rich.console import Console
from rich.logging import RichHandler


def configure_logging(log_level: str = "INFO") -> None:
    """Configure structured logging for the application."""

    # Rich handler for beautiful console output
    rich_handler = RichHandler(
        console=Console(stderr=True),
        rich_tracebacks=True,
        tracebacks_show_locals=True,
        show_time=True,
        show_path=True,
    )

    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[rich_handler],
    )

    # Structlog processors chain
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.dev.ConsoleRenderer(colors=True),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = "documind") -> structlog.BoundLogger:
    """Get a bound structlog logger."""
    return structlog.get_logger(name)
